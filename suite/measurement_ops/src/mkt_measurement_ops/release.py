"""Local operator approval and guarded restoration of a previously live version."""

import argparse

from .jobs import JobStore
from .workflow import JobState


def snapshot(version):
    vid = str(version.get("containerVersionId") or "")
    fp = version.get("fingerprint")
    if not vid.isdecimal() or not isinstance(fp, str) or not fp or version.get("deleted"):
        raise ValueError("Missing or deleted GTM version or fingerprint")
    return {"id": vid, "fingerprint": fp}


def latest(job, kind):
    return next(item for item in reversed(job.evidence) if item.get("kind") == kind)


def verify_live(client, evidence, expected):
    live = client.get_live_version(evidence["account_id"], evidence["container_id"])
    if snapshot(live) != expected:
        raise ValueError("Live version changed; review again")


def operator(store, writer, job_id, action, prompt=input):
    job = store.get(job_id)
    v = latest(job, "gtm_version")
    current = {"id": str(v["version_id"]), "fingerprint": v["fingerprint"]}
    previous = v["previous"]
    source, target = previous, current
    account, container = v["account_id"], v["container_id"]
    if action == "rollback":
        if job.state not in (JobState.PUBLISHED, JobState.PRODUCTION_VERIFIED):
            raise ValueError("Only a published job can be rolled back")
        writer._ensure_publish(True)
        source, target = current, previous
    elif action != "approve" or job.state != JobState.PREVIEW_VERIFIED:
        raise ValueError("Approval requires a preview-verified job")
    verify_live(writer, v, source)
    phrase = f"{action} {account}/{container} {source['id']}->{target['id']}"
    print("Site", ascii(job.site_key), "job", ascii(job.id), "target fingerprint", ascii(target["fingerprint"]))
    if prompt("Review the version in GTM. Type exactly " + phrase + " to proceed: ") != phrase:
        raise PermissionError("Operator cancelled")
    verify_live(writer, v, source)
    evidence = {"kind": "operator_" + action, "target": target, "source": source}
    if action == "approve":
        store.claim(job_id, expected=job.state, target=JobState.APPROVED, evidence=evidence)
        return
    store.claim(job_id, expected=job.state, target=JobState.ROLLING_BACK, evidence=evidence)
    try:
        writer.publish_version(account, container, target["id"], confirm=True, fingerprint=target["fingerprint"])
        verify_live(writer, v, target)
    except Exception:
        store.claim(
            job_id,
            expected=JobState.ROLLING_BACK,
            target=JobState.FAILED,
            evidence={"kind": "rollback_uncertain", "reconciliation_required": True},
        )
        raise RuntimeError("Check live GTM version before further changes") from None
    store.claim(job_id, expected=JobState.ROLLING_BACK, target=JobState.ROLLED_BACK)


def main():
    from .gtm import GoogleTagManagerWriter

    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("approve", "rollback"))
    parser.add_argument("job_id")
    args = parser.parse_args()
    operator(JobStore.from_env(), GoogleTagManagerWriter.from_env(), args.job_id, args.action)
