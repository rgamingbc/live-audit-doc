# Reference — Audit Checklist (Phase 2)

Domain-neutral. For every screen / endpoint touched, walk all three classes.
**Confirm against the live run + the datastore — never trust the code's claim.**
The examples are illustrative — apply the *class*, not the specific example.

---

## Class A — Unfinished / not wired

| Symptom | How to detect |
|---|---|
| Button does nothing real | Handler `console.log`s or returns a fake `{ok:true}` without any API call. Grep the handler; watch the network tab on click. |
| Placeholder / mock data | Hardcoded rows, `example.com`, `/mock/`, `lorem`, fabricated names/emails. |
| Frontend calls a 404 route | The endpoint was never mounted, or the path is wrong (e.g. `/api/x/y` vs `/api/y/x`). curl the exact path → 404. |
| Empty tab / "to be implemented" | Tab renders null or a stub. |
| UI with no backend | The whole table/controller was never built — the screen is a shell. Decide: hide it (reversible) vs build it. |

**Typical signatures:** a modal that shows a success toast but fires zero API
calls; a report page seeded with static mock rows; a menu item whose route
exists but whose backend endpoint returns 404.

---

## Class B — Leaked raw code / wrong brand / wrong locale

| Symptom | How to detect |
|---|---|
| Raw i18n key as text | User sees `module.section.key`. Cause: the key is missing in the active locale, or the `t()` helper has no default. **Check ALL locales, not just the default.** |
| Un-interpolated variable | `{name}` / `{{amount}}` shown literally. Cause: a template inlines a raw value a format/hide helper never wrapped. Use the helper; don't inline raw `{var}`. |
| Off-by-one locale block | A whole locale section shifted by one key → every value shows the neighbour's text. Fix per-key against a correct locale as source of truth (do NOT bulk-shift — some locales lack keys others have). |
| Debug output in UI | `console.log`, a stack trace, or a raw JSON dump visible to the user. |
| Wrong brand / logo / theme | For multi-brand/white-label apps, a user sees another brand's logo/name. Root cause is usually host→brand resolution or a hardcoded asset. |
| Cross-locale/format leak | A value that should be hidden or formatted (e.g. a code, an internal id) appears raw. |

Detection: render the page, scan `body` text for `word.word.word` patterns and
`{...}` patterns (see `e2e-live-test.md`), and eyeball the screenshot.

---

## Class C — Hidden bugs (the dangerous ones)

| Symptom | Root cause / how to detect |
|---|---|
| HTTP 500 on a list/report | (a) a query literal not in the DB enum → cast/whitelist it; (b) an ORM `attributes:[...]` field in the wrong case vs the column; (c) a JOIN/`attributes` on a table/column that doesn't exist; (d) a `GROUP BY`/`ORDER BY` expression not byte-identical to the `SELECT`. Reproduce with the real request **including the `Origin` header** — a bare curl can mask it. |
| **Fake success** | UI/handler reports success but the datastore never changed. Cause: wrote to a field the ORM silently drops (wrong/nonexistent name), or returned an optimistic response with no write. **Detect by diffing the record before/after.** This is the #1 thing to hunt. |
| Missing scope (multi-user/tenant) | An endpoint returns other users'/tenants' rows because it trusts a client-supplied id or has no scope filter. Test: as user X you see only X's rows; an admin still sees all. |
| Empty-vs-NULL on UNIQUE column | An "optional" field stored as `''` collides on a UNIQUE index (the second empty row fails); it should store `NULL` (SQL permits many NULLs). Check the constraint + how "empty" is stored. |
| Auth bypass / wrong gate | A route behind only a "logged-in" check but not a role check → a low-priv token reaches privileged data. Test each role: privileged=200, unprivileged=403, none=401. |
| Missing idempotency | A state-changing action with no idempotency key double-applies on retry/concurrency. Test: fire the same key twice → the second must be a no-op. |
| Silent write drop | The ORM model doesn't declare the field → the write is silently discarded → "success" but no change. Confirm the column exists AND the model declares it. |

**Typical signatures:** a value "updated" in the UI but unchanged in the DB
because the code wrote a non-existent column; a dashboard showing every tenant's
totals because the endpoint wasn't scoped; a status literal not present in the
DB enum → the whole list endpoint 500s.

---

## Audit output

For each finding record: **file:line → symptom → root cause → severity
(CRIT/HIGH/MED/LOW) → fix → verified?**. CRIT = wrong money/amounts, auth
bypass, cross-user/tenant leak, or fake success. Feed confirmed findings into the
Phase-4 report; fix CRIT/HIGH before declaring done.

## Don't-trust-the-handover rule

A prior note / commit message / proposal saying "all fake data" or "already
fixed" is a *lead*, not a *fact*. Re-verify each claim on the live run + the
datastore before acting — claims are frequently stale or wrong (things marked
"done" that weren't, and "broken" that worked).
