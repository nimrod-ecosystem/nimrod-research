# tools/hooks: the checks run before anything is committed or pushed

| Hook | Runs |
|---|---|
| `pre-commit` | `tools/guard.py --staged` (nothing personal in the files) and `tools/check.py` (every pack passes) |
| `commit-msg` | `tools/guard.py --message` (nothing personal in the message) |
| `pre-push` | `tools/check.py --push`: the packs, plus every commit being pushed: its message, its files, secrets and sizes |

**Turn them on** (once per clone; GitHub Desktop uses them too):

    git config core.hooksPath tools/hooks

**The name list is not in this repo.** `tools/guard.py` reads it from `.git/info/nimrod-blocked-names` in the clone,
untracked; without it, the guard compares words by one-way hash, the same as the Nimrod site's check.

The hooks need Python (`py -3`, `python3` or `python`). Without it they refuse rather than let anything through.
