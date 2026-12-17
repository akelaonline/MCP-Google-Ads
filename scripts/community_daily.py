"""Daily opt-in local reports for explicitly selected accounts and properties."""

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path


def private(path):
    if (
        path.is_symlink()
        or path.stat().st_uid != os.getuid()
        or path.stat().st_mode & 0o077
    ):
        raise PermissionError("Use an owner-only folder (700) and files (600)")
    return path


def commands(home):
    result = []
    if (home / "plan.json").exists():
        private(home / "ads.env")
        result.append(
            (
                "ads",
                [
                    str(home / "ads/bin/google-ads-monitor"),
                    str(private(home / "plan.json")),
                ],
            )
        )
    config = home / "sites.json"
    if config.exists():
        sites = json.loads(private(config).read_text(encoding="utf-8"))
        if not isinstance(sites, dict):
            raise ValueError("Expected a map of site aliases")
        for alias, site in sites.items():
            if not re.fullmatch("[a-zA-Z0-9_-]{1,64}", alias):
                raise ValueError("Invalid alias")
            ids = [site[k] for k in ("account", "container", "property")]
            tags, events = site["tags"], site["events"]
            if (
                not isinstance(tags, list)
                or not isinstance(events, list)
                or not tags
                or not events
            ):
                raise ValueError("Provide tag IDs and events for each site")
            if not all(re.fullmatch("[0-9]+", v) for v in ids + tags) or not all(
                re.fullmatch("[A-Za-z_][A-Za-z0-9_]{0,39}", v) for v in events
            ):
                raise ValueError("Invalid measurement IDs or events")
            cmd = [str(home / "measurement/bin/measurement-monitor"), *ids]
            for value in tags:
                cmd.extend(["--tag", value])
            for value in events:
                cmd.extend(["--event", value])
            result.append(("site-" + alias, cmd))
    if not result:
        raise ValueError("Create plan.json or sites.json first")
    return result


def run_one(home, name, cmd):
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("GOOGLE_", "GTM_", "GA4_", "MEASUREMENT_", "PYTHON"))
    }
    if name == "ads":
        env["GOOGLE_ADS_MCP_ENV_FILE"] = str(home / "ads.env")
    try:
        p = subprocess.run(
            cmd, env=env, cwd=home, timeout=600, capture_output=True, check=False
        )
        data = json.loads(p.stdout)
        if (
            not isinstance(data, dict)
            or p.returncode not in (0, 1, 2)
            or ("accounts" if name == "ads" else "live_version") not in data
        ):
            raise ValueError("No valid report")
        return {"code": p.returncode, "result": data}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"code": 2, "result": {"status": "unknown"}}


def notify(code):
    message = "Community MCP: " + (
        "monitor error or incomplete data" if code == 2 else "review alerts"
    )
    if sys.platform == "darwin":
        cmd = [
            "/usr/bin/osascript",
            "-e",
            f'display notification "{message}" with title "MCP"',
        ]
    elif shutil.which("notify-send"):
        cmd = ["notify-send", "MCP", message]
    else:
        return False
    try:
        return subprocess.run(cmd, timeout=10, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prefix", type=Path, default=Path.home() / ".google-community-mcp"
    )
    parser.add_argument("--notify", action="store_true")
    parser.add_argument(
        "--check", action="store_true", help="Check local file selection only"
    )
    args = parser.parse_args()
    os.umask(0o077)
    try:
        home = private(args.prefix.expanduser().absolute())
        jobs = commands(home)
    except (KeyError, TypeError, OSError, ValueError):
        print("Check private directory, profile and plan files.", file=sys.stderr)
        if args.notify and not args.check:
            notify(2)
        return 2
    if args.check:
        print(len(jobs), "jobs selected. No network requests.")
        return 0
    with (home / "daily.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 2
        data = {name: run_one(home, name, cmd) for name, cmd in jobs}
        code = max(v["code"] for v in data.values())
        with tempfile.NamedTemporaryFile(mode="w", dir=home, delete=False) as out:
            json.dump(
                {"utc": datetime.now(UTC).isoformat(), "code": code, "reports": data},
                out,
            )
        os.replace(out.name, home / "daily.json")
        print("Daily status", code, "report", home / "daily.json")
        if code and args.notify and not notify(code):
            print("Desktop notification unavailable", file=sys.stderr)
        return code


if __name__ == "__main__":
    raise SystemExit(main())
