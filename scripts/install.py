"""Install a reviewed copy of the client for the current user."""
import argparse
import json
import os
from pathlib import Path
import plistlib
import shlex
import subprocess
import sys

import sync

HOME = Path.home()
ROOT = HOME / ".local/share/codex-sync"
LABEL = "local.codex.instructions"
PYTHON = sys.executable


def schedule():
    args = [PYTHON, str(ROOT / "sync.py"), "--quiet"]
    if sys.platform == "darwin":
        plist = HOME / "Library/LaunchAgents" / (LABEL + ".plist")
        job = dict(Label=LABEL, ProgramArguments=args, StartInterval=300, RunAtLoad=True,
                   EnvironmentVariables={"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"})
        content = plistlib.dumps(job)
        sync.require(not plist.exists() or plist.read_bytes() == content, "existing job differs")
        sync.write(plist, content)
        domain = f"gui/{os.getuid()}"
        if subprocess.run(["launchctl", "print", domain + "/" + LABEL], capture_output=True).returncode:
            subprocess.run(["launchctl", "bootstrap", domain, str(plist)], check=True)
    elif sys.platform.startswith("linux"):
        result = subprocess.run(["crontab", "-l"], capture_output=True, env=dict(os.environ, LC_ALL="C"))
        sync.require(result.returncode == 0 or b"no crontab for" in result.stderr,
                     "cannot read existing crontab")
        prior = result.stdout
        entry = ("*/5 * * * * " + shlex.join(args) + " >/dev/null 2>&1 # " + LABEL).encode()
        if entry not in prior.splitlines():
            sync.require(LABEL.encode() not in prior, "existing job differs")
            sync.write(ROOT / "previous.crontab", prior)
            subprocess.run(["crontab", "-"], input=prior + b"\n" + entry + b"\n", check=True)
    else:
        raise ValueError("unsupported scheduler")


def shell_hook(shell):
    rc = HOME / ("." + shell + "rc")
    sync.require(not rc.is_symlink(), "shell profile is a link")
    command = shlex.join([PYTHON, str(ROOT / "sync.py"), "--quiet"])
    hook = f"""
# BEGIN {LABEL}
function codex() {{
  {command} || printf '%s\\n' 'Using existing Codex instructions. Check sync status.' >&2
  command codex "$@"
}}
# END {LABEL}
"""
    prior = rc.read_text() if rc.exists() else ""
    if hook in prior:
        return
    sync.require(LABEL not in prior, "shell hook differs")
    sync.write(ROOT / ("previous." + shell + "rc"), prior.encode())
    with rc.open("a") as stream:
        stream.write(hook)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("trusted", type=Path, help="independently verified SSH allowed-signers file")
    parser.add_argument("--shell", choices=["bash", "zsh"])
    parser.add_argument("--schedule", action="store_true")
    parser.add_argument("--private", type=Path, help="local extensions")
    parser.add_argument("--expected", type=Path, help="optional hashes of original files")
    args = parser.parse_args()
    home = Path(os.environ.get("CODEX_HOME", HOME / ".codex")).resolve()
    config = {"url": args.url, "home": str(home)}
    if args.expected:
        config["expected"] = json.loads(args.expected.read_text())
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, data in [("trusted", args.trusted.read_bytes()),
                       ("source.json", json.dumps(config).encode())]:
        path = ROOT / name
        sync.require(not path.exists() or path.read_bytes() == data, f"existing {name} differs")
        sync.write(path, data)
    if args.private:
        private = ROOT / "local.json"
        sync.require(not private.exists() or private.read_bytes() == args.private.read_bytes(),
                     "private settings already exist")
        sync.write(private, args.private.read_bytes())
    sync.write(ROOT / "sync.py", Path(sync.__file__).read_bytes())
    subprocess.run([PYTHON, str(ROOT / "sync.py"), "--install"], check=True)
    if args.schedule:
        schedule()
    if args.shell:
        shell_hook(args.shell)


if __name__ == "__main__":
    main()
