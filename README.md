# Codex multi-agent setup

Keep investigation, coding and review in the main conversation. Ask for a named specialist when you want one. Six role definitions cover diagnosis, design, implementation, QA, review and Slack briefs.

## Using the instructions

- “Check this issue” starts a read-only investigation in main chat.
- “Fix and test this” keeps both tasks in main chat.
- “Problem Finder, investigate this” requests one specialist.
- “QA Agent and PR Reviewer, check this patch” requests two independent assessments of the same revision.

The shared files live under `instructions/`. Global instructions go in the Codex home directory and role definitions go in its `agents/` subdirectory. Existing repository instructions still apply.

## Optional signed sync

Use Python 3.11 or newer, Git with SSH signature support, and OpenSSH. Review the installer and client before running them. Get an allowed-signers file from the maintainer over a trusted channel. It contains a principal and the trusted SSH public key. Verify the fingerprint separately. Never copy a private key to a client.

From a reviewed checkout with a public HTTPS GitHub origin ending in `.git`, verify the revision first. Choose Bash or Zsh for your shell.

```sh
git -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$HOME/.config/instructions.trusted" verify-commit HEAD &&
python3 scripts/install.py "$(git remote get-url origin)" "$HOME/.config/instructions.trusted" --schedule --shell zsh
```

The initial install backs up and replaces the seven managed paths. Check your existing files first. Other agents, authentication, local settings and history stay outside the repository. Pass an optional private JSON file with `--private` on the initial install. Its `notes` maps managed filenames to extra instructions and `models` maps role names to local model choices.

The background check runs every five minutes using a user LaunchAgent on macOS or cron on Linux. The shell option adds a check before interactive CLI launches in new shells. Omit either option to skip it. Desktop sessions rely on the background check. Start a new session after an update.

```sh
python3 ~/.local/share/codex-sync/sync.py --status
python3 ~/.local/share/codex-sync/sync.py
```

The client fetches public main without credentials. It checks the pinned signer, fast-forward history, file format and local changes before writing. It never uploads files or runs downloaded code. Installer and client upgrades require separate manual review. An unavailable source or rejected revision leaves the existing instructions in use. Check the status timestamp to spot a stalled scheduler.

## Maintenance and recovery

Edit the shared templates in a separate checkout. Inspect the staged diff and author metadata for private data. Test with `python3 scripts/test_sync.py`. Sign the reviewed commit with the trusted SSH signing key before pushing to main. Publish a signed revert to undo a bad release.

Local edits to managed paths stop updates. Preserve them elsewhere, move desired additions into the local client’s `local.json`, restore the managed files to their last installed contents and rerun sync. Backups live in `~/.local/share/codex-sync/backups/`.

To stop syncing, remove the marked shell block and the matching `local.codex.instructions` cron line or unload and remove its LaunchAgent. Restore the desired backup before removing the client directory.
