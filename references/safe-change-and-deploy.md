# Reference — Safe Change & Deploy (always on)

Domain-neutral principles for changing a live system safely. Any change to a
production **money / auth / stored-data** path is effectively irreversible if you
get it wrong — treat it accordingly.

> Project specifics (which host, how to SSH, how to run the DB client, how to
> restart the service, the deploy command) belong in the **project's own
> CLAUDE.md / runbook**, not in this skill. Read that first and use its
> conventions. This file is the method; the project supplies the specifics.

## Before the change

1. **Back up the exact target, timestamped.** Files: copy to `x.bak-<timestamp>`.
   Data: export every table you will touch (back up ALL of them — miss one and
   you can't roll back that part).
2. **Write the rollback command down before running the forward one.**
3. **Wrap data mutations in a transaction** with fail-fast (`BEGIN; …; COMMIT;`
   + stop-on-error) so a mid-way failure rolls back cleanly → zero residue.

## Making the change

- **Patch only what changed; don't overwrite whole files.** Production files
  often diverge from your local HEAD (prior hot-fixes). Generate a diff of just
  your change and apply it fuzzily so unrelated hot-fixes survive. Overwriting a
  whole file can silently revert someone else's production patch.
- **Syntax-/type-check before restart** (run the checker where the correct
  module/project context exists — a scratch dir may give a false failure).
- **Restart, then health-check.** Poll the health endpoint until healthy; a
  restart has a brief window where the port isn't bound (transient error is
  normal — retry a few times).

## After the change

- **Verify with real data + real numbers**, through the real UI/API path.
- **Restore to zero residue**: delete test rows, revert any nudged values to
  their exact originals, then **re-query to PROVE 0 residue**.
- **Zero regression**: spot-check the unrelated flows that worked before.
- Keep the backup until the user confirms the change is stable.

## "Answer first, don't modify" mode

When the user asks you to *diagnose* ("why… / 點解 / 比我知答案先，唔做任何修改"),
do **read-only** investigation and report root cause + a proposed fix. **Change
nothing** until they say to proceed. Confirm the scope of words like
"clear / reset / wipe" (only-the-bad vs everything) before any destructive op.

## Verifying a public endpoint honestly (common traps)

- **Always send the `Origin` header** on API checks; a no-Origin request can
  *falsely pass* CORS while a real browser is blocked.
- CDNs/WAFs may block scripting user-agents — use a real browser User-Agent, or
  run the request from the browser context.
- Secrets (DB passwords, tokens) come from the app's own config/env — read them
  there, never hardcode them into a script or commit them.
- If your shell expands `$` inside inline commands and it corrupts SQL or a
  hash, put the payload in a file and feed the file (file contents aren't
  shell-expanded).
- A fresh build must actually differ — clear stale build caches, and confirm the
  new asset/version hash is really live before claiming it deployed.
- When clean-replacing a web directory, **preserve served-content dirs you
  didn't rebuild** (e.g. an uploaded-help folder) so you don't wipe live assets.
