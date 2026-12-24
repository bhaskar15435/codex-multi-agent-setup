"""Exercise the real signing, verification and install path on a disposable remote."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import sync


class SyncTests(unittest.TestCase):
    def test_updates(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, client, home = root / "source", root / "client", root / "home"
            source.mkdir()
            client.mkdir()
            home.mkdir()
            shutil.copytree(Path(__file__).resolve().parents[1] / "instructions", source / "instructions")
            key = root / "temporary"
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "test",
                            "-f", str(key)], check=True)
            (client / "trusted").write_text("test " + key.with_suffix(".pub").read_text())
            (client / "source.json").write_text(json.dumps({
                "home": str(home), "url": "https://github.com/example/instructions.git"}))

            def run(*args):
                return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                       "-c", "core.hooksPath=/dev/null", "-c", "gpg.format=ssh",
                                       "-c", f"user.signingkey={key}", *args], cwd=source,
                                      capture_output=True, check=True).stdout

            def commit(signed=True):
                run("add", "instructions")
                run("commit", "-S" if signed else "--no-gpg-sign", "-m", "test revision")

            real_git = sync.git

            def redirect(*args):
                if args[0] == "fetch":
                    args = (*args[:-2], str(source), args[-1])
                return real_git(*args)

            run("init", "-b", "main")
            commit()
            original = run("rev-parse", "HEAD").decode().strip()
            rules = source / "instructions/AGENTS.md"
            (home / "AGENTS.md").write_text("previous")
            with patch.object(sync, "ROOT", client), patch.object(sync, "git", redirect):
                self.assertIn("updated 7", sync.update(True))
                self.assertEqual(next((client / "backups").glob("*/AGENTS.md")).read_text(), "previous")
                self.assertIn("updated 0", sync.update(False))
                before = sync.read(home)
                rules.write_text(rules.read_text() + "\nAn update.\n")
                commit(False)
                with self.assertRaisesRegex(ValueError, "verify-commit"):
                    sync.update(False)
                self.assertEqual(before, sync.read(home))
                role = source / "instructions/agents/qa_agent.toml"
                valid = role.read_bytes()
                role.write_text("[")
                commit()
                with self.assertRaises(ValueError):
                    sync.update(False)
                self.assertEqual(before, sync.read(home))
                role.write_bytes(valid)
                commit()
                (home / "AGENTS.md").write_text("local change")
                with self.assertRaisesRegex(ValueError, "local edits"):
                    sync.update(False)
                self.assertEqual((home / "AGENTS.md").read_text(), "local change")
                (home / "AGENTS.md").write_bytes(before["AGENTS.md"])
                real_write = sync.write

                def fail_state(path, data):
                    if path.name == "state.json":
                        raise OSError("simulated failure")
                    real_write(path, data)

                with patch.object(sync, "write", fail_state), self.assertRaises(OSError):
                    sync.update(False)
                self.assertEqual(before, sync.read(home))
                self.assertIn("updated 1", sync.update(False))
                recovered = sync.read(home)
                run("update-ref", "refs/heads/main", original)
                with self.assertRaisesRegex(ValueError, "merge-base"):
                    sync.update(False)
                source.rename(root / "offline")
                with self.assertRaisesRegex(ValueError, "fetch"):
                    sync.update(False)
                self.assertEqual(recovered, sync.read(home))


if __name__ == "__main__":
    unittest.main()
