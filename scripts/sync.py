"""Pull signed instruction updates. Requires Python 3.11+, OpenSSH and Git."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tomllib

ROLES = ("architecture_agent", "coding_agent", "pr_reviewer",
         "problem_finder", "qa_agent", "slack_reader")
FILES = ("AGENTS.md",) + tuple(f"agents/{role}.toml" for role in ROLES)
ROOT = Path(__file__).resolve().parent
os.umask(0o077)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(data)
    os.replace(temp.name, path)


def hashes(contents):
    return {name: hashlib.sha256(value).hexdigest() for name, value in contents.items()}


def read(home):
    require(not (home / "agents").is_symlink(), "linked agent directory")
    result = {}
    for name in FILES:
        path = home / name
        require(not path.is_symlink(), f"linked file {name}")
        if path.exists():
            result[name] = path.read_bytes()
    return result


def git(*args):
    # Ignore user and system Git settings, including credential helpers and URL rewrites.
    env = dict(PATH=os.environ["PATH"], HOME=str(ROOT), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    p = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "gpg.format=ssh",
                        "-c", f"gpg.ssh.allowedSignersFile={ROOT / 'trusted'}",
                        "--git-dir", str(ROOT / "cache.git"), *args],
                       capture_output=True, env=env, timeout=25)
    require(p.returncode == 0, f"Git {args[0]} failed")
    return p.stdout


def render(rev, private):
    result = {}
    for name in FILES:
        blob = git("show", f"{rev}:instructions/{name}")
        require(0 < len(blob) <= 65536, f"unexpected size for {name}")
        text = blob.decode()
        note = private.get("notes", {}).get(name, "")
        if name == "AGENTS.md":
            require("main chat" in text.lower() and "explicitly" in text, "missing routing rule")
            text += ("\n" + note.rstrip() + "\n") if note else ""
        else:
            role = Path(name).stem
            fields = tomllib.loads(text)
            require(set(fields) == {"name", "description", "developer_instructions"}
                    and fields["name"] == role and all(isinstance(v, str) and v.strip()
                    for v in fields.values()), f"unexpected fields in {name}")
            if note:
                fields["developer_instructions"] += "\n" + note.strip() + "\n"
            if role in private.get("models", {}):
                fields["model"] = private["models"][role]
            if note or role in private.get("models", {}):
                text = "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n"
                               for k, v in fields.items())
                require(tomllib.loads(text) == fields, f"invalid local settings for {role}")
        result[name] = text.encode()
    return result


def update(initial):
    config = json.loads((ROOT / "source.json").read_text())
    url = config["url"]
    require(re.fullmatch(r"https://github[.]com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+[.]git", url),
            "invalid public source")
    home = Path(config["home"])
    require(home.is_absolute() and not (home / "AGENTS.override.md").exists(),
            "check instruction home or override")
    state = ROOT / "state.json"
    old = json.loads(state.read_text()) if state.exists() else None
    require(old or initial, "first install requires --install")
    if not (ROOT / "cache.git").exists():
        git("init", "--bare", "--quiet")
    git("fetch", "--quiet", "--no-tags", "--no-recurse-submodules", url, "refs/heads/main")
    rev = git("rev-parse", "FETCH_HEAD").decode().strip()
    git("verify-commit", rev)
    if old:
        git("merge-base", "--is-ancestor", old["revision"], rev)
    private = ROOT / "local.json"
    target = render(rev, json.loads(private.read_text()) if private.exists() else {})
    before = read(home)
    if old:
        require(hashes(before) == old["hashes"], "local edits detected, preserving all files")
    elif config.get("expected") is not None:
        require(hashes(before) == config["expected"], "initial files changed")
    changed = [n for n in FILES if target[n] != before.get(n)]
    if changed:
        backup = ROOT / "backups" / str(time.time_ns())
        for name, data in before.items():
            write(backup / name, data)
        require(read(backup) == before, "backup mismatch")
    applied = []
    try:
        for name in changed:
            path = home / name
            require(read(home).get(name) == before.get(name), f"concurrent edit to {name}")
            write(path, target[name])
            applied.append(name)
        require(read(home) == target, "readback mismatch")
        git("update-ref", "refs/heads/installed", rev)
        write(state, json.dumps(dict(revision=rev, hashes=hashes(target))).encode())
    except BaseException:
        for name in reversed(applied):
            path = home / name
            if not path.is_symlink() and path.read_bytes() == target[name]:
                if name in before:
                    write(path, before[name])
                else:
                    path.unlink()
        raise
    return f"ok {rev} updated {len(changed)} files"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    status = ROOT / "status.txt"
    if args.status:
        print(status.read_text().strip() if status.exists() else "No check recorded")
        return
    with (ROOT / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            message = update(args.install)
        except Exception as exc:
            reason = str(exc) if type(exc) is ValueError else type(exc).__name__
            message = "sync failed: " + reason
            write(status, f"{time.ctime()} {message}\n".encode())
            sys.exit(message)
        write(status, f"{time.ctime()} {message}\n".encode())
        if not args.quiet:
            print(message)


if __name__ == "__main__":
    main()
