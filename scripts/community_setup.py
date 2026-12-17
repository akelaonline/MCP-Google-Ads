"""Install a fresh, isolated community suite and rehearse GTM without Google."""

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prefix", type=Path, default=Path.home() / ".google-community-mcp"
    )
    args = parser.parse_args()
    if os.name != "posix" or sys.version_info < (3, 11):
        parser.error("Requires macOS/Linux and Python 3.11+")
    os.umask(0o077)
    home = args.prefix.expanduser().absolute()
    if home.exists() or home.is_symlink():
        parser.error("Choose a fresh --prefix. Existing installations are preserved.")
    home.mkdir(mode=0o700, parents=True)
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("GOOGLE_", "GTM_", "GA4_", "MEASUREMENT_", "PYTHON"))
    }
    env["FASTMCP_CHECK_FOR_UPDATES"] = "off"
    for name, source, extras in (
        ("ads", ROOT, "auth"),
        ("measurement", ROOT / "suite" / "measurement_ops", "oauth,web"),
    ):
        prefix = home / name
        venv.EnvBuilder(with_pip=True).create(prefix)
        python = str(prefix / "bin" / "python")
        subprocess.run(
            [python, "-m", "pip", "install", f"{source}[{extras}]"],
            env=env,
            cwd=home,
            check=True,
        )
        subprocess.run([python, "-m", "pip", "check"], env=env, cwd=home, check=True)
    subprocess.run(
        [str(home / "measurement/bin/measurement-demo")], env=env, cwd=home, check=True
    )
    import shutil

    shutil.copyfile(ROOT / "scripts/community_daily.py", home / "daily.py")
    print("Demo OK. Installed without Google credentials or scheduling.")
    print("Ads:", home / "ads/bin/google-ads-mcp")
    print("Measurement:", home / "measurement/bin/mkt-measurement-ops")
    print("Next:", ROOT / "docs" / "COMMUNITY_QUICKSTART.md")


if __name__ == "__main__":
    main()
