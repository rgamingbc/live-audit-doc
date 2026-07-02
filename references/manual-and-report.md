# Reference — Deliverables (Phase 3 + 4)

Two separate documents. Never mix them, never publish the internal one to a
customer-facing location.

---

## Phase 3 — Customer user manual (`templates/customer-manual.html`)

Audience: the operator / administrator / end-user. They must be able to DO the
task by following it.

Rules:
- **Real screenshots** from the Phase-1 live run, in order, one per step.
- **Customer's language** (e.g. 繁中 / 簡中 / EN / TH). Match their locale.
- **Professional wording. NO emoji.** (Vector/`<svg>` icons are fine; Unicode
  emoji are not.)
- **NO raw code**: no API paths, SQL, JSON, env vars, internal IDs, stack traces.
- Structure: title → what this feature is (1-2 lines) → numbered steps (each =
  screenshot + short instruction) → common questions → do/don't.
- Deliver as an HTML file the user can open in a browser. If it should be served
  online, put it in the **customer help path only** (e.g. `/help/`), never the
  internal report dir.
- Password-gate it only if it contains sensitive operational detail (client-side
  gate = keeps casual/players out, not high security; store a hash, never the
  plaintext, and share the password only in chat).

Start from `templates/customer-manual.html` and swap in the screenshots + steps.

---

## Phase 4 — Internal E2E + Audit report (`templates/audit-report.html`)

Audience: engineer / operator / next session. Full truth, evidence-backed.

Must contain:
1. **Scope** — what feature/change, which files, which environment/host.
2. **E2E step table** — step → expected → actual → PASS/FAIL, with screenshot
   links.
3. **Findings** — every Phase-2 item: `symptom → root cause → severity → fix →
   verified?`. Order by severity (CRIT first).
4. **Datastore evidence** — before/after values for money/data flows;
   residue-cleanup proof (0 rows).
5. **Deploy notes** — bundle hash / commit, backup path, rollback command,
   health-check result, zero-regression spot-checks.
6. **Open items / recommendations** — anything deferred, with why.

Keep it INTERNAL. Put it under an `internal/` (or `docs/.../internal/`) path that
is never deployed to a public/customer directory. If your build clean-replaces a
web dir, this file must not live in the served tree.

---

## Screenshot capture without a browser MCP

If a browser-automation MCP can't save to an accessible path, use Playwright to
render + screenshot to `/tmp/...`, then read the PNG back to confirm before
embedding. To embed in HTML without external files, base64 the PNG into an
`<img src="data:image/png;base64,...">` (works offline, single-file deliverable).

## Honesty in the report

- If a step could not be run (e.g. no test account for a role), SAY SO — don't
  imply it passed.
- If a finding is deterministic-by-logic but not visually re-run, state that
  distinction.
- "done + verified" in the report requires the Definition-of-Done in SKILL.md.
