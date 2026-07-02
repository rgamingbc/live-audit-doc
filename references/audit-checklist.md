# Reference — Audit Checklist (Phase 2)

For every screen / endpoint touched, walk all three classes. **Confirm against
the live run + the datastore — never trust the code's own claim.**

---

## Class A — Unfinished / not wired

| Symptom | How to detect |
|---|---|
| Button does nothing real | Handler `console.log`s or returns a fake `{status:true}` without an API call. Grep the handler; watch the network tab on click. |
| Placeholder / mock data | Hardcoded rows, `example.com`, `/mock/`, `lorem`, fabricated emails/phones. |
| Frontend calls a 404 route | The endpoint the frontend hits was never mounted, or the path is wrong (e.g. `/api/messages/member` vs `/api/members/messages/member`). curl the exact path → 404. |
| Empty tab / "to be implemented" | Tab renders null or a stub. |
| Feature has UI but no backend | The whole DB table / controller was never built — the UI is a shell. Decide: hide the menu (reversible) vs build it. |

**Signature we hit before:** a modal that showed a success toast but sent zero
API calls; a report page seeded with static mock rows; menu items whose route
existed but backend endpoint returned 404.

---

## Class B — Leaked raw code / brand / currency

| Symptom | How to detect |
|---|---|
| Raw i18n key as text | User sees `module.section.key`. Cause: locale file missing that key, or the `t()` helper doesn't support a default and the key is absent in the active locale. Check ALL locales, not just the default. |
| Un-interpolated variable | `{currency}` / `{{amount}}` shown literally. Cause: template interpolates a raw value that a hide/format helper never wrapped. Use the format helper, don't inline the raw `{var}`. |
| Off-by-one locale block | An entire locale section shifted by one key → every value shows the neighbouring string's text. Fix per-key against a correct locale as source-of-truth (do NOT bulk-shift; some locales have keys others lack). |
| Debug output | `console.log`, stack trace, or JSON dump visible to the user. |
| Brand leak (white-label) | Wrong logo / site name for the tenant (e.g. tenant B shows platform A's brand). Root cause is usually host→tenant resolution or a hardcoded asset. |
| Currency/PII leak | A currency code that should be hidden appears; another tenant's rows appear in a list. |

**Signatures we hit before:** raw `AFFILIATE.CREDIT.WALLETTITLE` on mobile;
`THB` appearing in a confirm modal because the template used raw `{currency}`
instead of the format helper; a locale block off-by-one so "Add" showed
"Unable to load merchant list".

Detection: render the page, scan `body` text for `word.word.word` patterns and
`{...}` patterns (see e2e-live-test.md), and eyeball the screenshot.

---

## Class C — Hidden bugs (the dangerous ones)

| Symptom | Root cause / how to detect |
|---|---|
| HTTP 500 on a report/list | (a) SQL enum literal not in the DB enum → cast `::text`; (b) ORM `attributes:[...]` using camelCase when the column is snake_case; (c) JOIN/`attributes` on a table/column that does not exist; (d) `GROUP BY`/`ORDER BY` expression not byte-identical to the `SELECT` expression. Reproduce with the real request **including the `Origin` header** — a bare curl can mask it. |
| **Fake success** | UI/handler reports success but the datastore never changed. Cause: wrote to a column the ORM silently drops (wrong/nonexistent field name), or returned an optimistic response. **Detect by diffing the row before/after** (see e2e-live-test.md). This is the #1 thing to hunt. |
| Cross-tenant leakage | An endpoint returns rows from other tenants because it trusts a client-supplied merchant/tenant id, or has no scope filter. Detect: log in as tenant X, confirm you only see X's rows; SUPER/admin still sees all. |
| Unique-constraint / NULL trap | An "optional" field stored as `''` collides on a UNIQUE index (second empty row fails); should store `NULL` (SQL allows multiple NULLs). Check the constraint + how empty is stored. |
| Auth bypass / wrong gate | A route protected only by `verifyJWT` but not a role check → a low-priv token reaches admin data. Test with each role: admin=200, member=403, no-auth=401. |
| Double-charge / no idempotency | A money action without an idempotency key can double-apply on retry/concurrency. Test: fire the same `client_ref` twice → second must be a no-op. |
| Silent column drop on write | Model doesn't declare the attribute → Sequelize drops it → "success" but no write. Confirm the column exists AND the model declares it. |

**Signatures we hit before:** points "adjusted" in UI but `members.points` never
changed because code wrote a non-existent `activity_points` column; dashboard
showing every merchant's totals because the endpoint wasn't tenant-scoped; a
`transaction_type='adjust'` literal that wasn't in the PG enum → whole report 500.

---

## Audit output

For each finding record: **file:line → symptom → root cause → severity
(CRIT/HIGH/MED/LOW) → fix → verified?**. CRIT = money wrong / auth bypass /
cross-tenant leak / fake success. Feed confirmed findings into the Phase-4
report; fix CRIT/HIGH before declaring done.

## Don't-trust-the-handover rule

A prior note / commit message / proposal saying "整頁假數據" or "已修好" is a
lead, not a fact. Re-verify each claim on the live run + datastore before acting
— claims are often stale or wrong (we have repeatedly found "done" items that
weren't, and "broken" items that worked).
