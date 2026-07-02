---
name: live-audit-doc
description: >-
  Post-development verification + documentation gate. Use AFTER building or
  changing any user-facing feature (frontend page, backend endpoint, admin
  panel, payment / wallet / auth flow, tenant / white-label logic) to PROVE it
  actually works in the LIVE / production-like environment and to produce
  client deliverables. Runs 4 phases: (1) E2E live-test every step in the real
  environment with token injection (never fake-typing passwords) + per-step
  screenshots + console/network capture; (2) audit for three defect classes —
  UNFINISHED work (placeholders, TODO, mock URLs, unwired endpoints), LEAKED
  raw code (raw i18n keys, un-rendered {vars}, debug logs, brand/currency
  leaks), and HIDDEN bugs (500s, cross-tenant leaks, "fake success" where the
  UI says OK but the DB never changed, missing/NULL columns); (3) generate a
  picture-rich customer-facing user manual (screenshots + step-by-step,
  professional language, no emoji, no raw code); (4) generate an internal
  E2E + Audit report with evidence screenshots and prioritized fixes. Enforces
  REAL-MONEY safety: backup before change, verify against real data, zero
  residue, zero regression. Trigger when the user says (any language): "做 E2E",
  "E2E test", "live audit", "live test", "使用說明書 / 用戶手冊", "圖文報告",
  "verify this feature", "confirm it works", "有冇 bug / 有冇隱藏 BUG",
  "有冇未完成 / 有冇 raw key / 有冇 code 出現", "test every step", "audit 清楚",
  or right after shipping any change that touches production users or money.
---

# Live Audit & Document

A repeatable **post-development gate**: after code is written, this skill proves
it works in the real environment, hunts the defects that unit tests miss, and
turns the run into two deliverables — a **customer manual** and an **internal
audit report**.

> Core belief: *"Compiles" and "looks done" are not "works".* The value of this
> skill is catching the gap between what the code **claims** and what the
> running system **actually does** — especially **fake success** (UI toast says
> "done" but the database never changed) and **leaked raw code** (an
> untranslated `i18n.key` or `{currency}` shown to a real user).

## When to run

Run this the moment a feature/change is "code-complete", BEFORE telling the user
it's done. Also run it when the user reports a bug, or asks to "audit",
"verify", or produce a manual/report. If the change is money- or auth-related,
running this is mandatory, not optional.

Skip only for pure-internal changes with no user-observable surface and no data
effect (e.g. a comment, a doc, a build-script tweak).

## The 4 phases (run in order; each gates the next)

### Phase 1 — E2E Live-Test every step
Drive the REAL environment (production or a production-like host), not a mock.
- **Auth by token injection, never fake passwords.** Get a token via the real
  login API (or mint one with the app's JWT secret), inject it as
  cookie + localStorage, then load the authed page. Entering a user's password
  by automation is forbidden.
- **Walk every step a real user takes**, in order. One assertion per step.
- **Capture at every step**: screenshot, console errors, failed network calls.
- **For money/data flows, verify the SIDE EFFECT in the datastore**, not just
  the UI response. A 200 + green toast is not proof; the row must have changed.
- Full pattern + reusable Playwright skeleton: `references/e2e-live-test.md`
  and `scripts/e2e_probe.py`.

### Phase 2 — Audit the three defect classes
For every screen/endpoint touched, check all three. Do NOT trust the code's
claim — confirm against the live run + the datastore.

1. **Unfinished** — placeholders, `TODO`/`FIXME`, `mock`/`example.com`/`/mock/`
   URLs, buttons that `console.log` instead of calling an API, endpoints the
   frontend calls that return 404 (route never mounted), tabs that render
   nothing.
2. **Leaked raw code** — raw i18n keys shown as text (`module.some.key`),
   un-interpolated `{var}` / `{{var}}`, debug `console.log`, stack traces in the
   UI, and **brand/currency/tenant leaks** (wrong logo, a hidden currency code
   appearing, another tenant's data).
3. **Hidden bugs** — HTTP 500 (often a silently-dropped column, an enum literal
   not in the DB enum, a Sequelize attribute in wrong case, a JOIN on a
   non-existent table/column), **cross-tenant leakage** (an endpoint not scoped
   by tenant id), **fake success** (handler returns computed success but never
   wrote to the datastore — e.g. writing to a column the model silently drops),
   and NULL/unique-constraint traps (empty string vs NULL on a UNIQUE column).
- Full checklist with real failure signatures: `references/audit-checklist.md`.

### Phase 3 — Customer user manual (picture-rich)
Produce a client-facing manual for what was verified.
- Real screenshots from Phase 1, step-by-step, in the customer's language.
- **Professional wording, NO emoji, NO raw code / API paths / SQL / JSON.**
- HTML the user can open in a browser. Never publish internal audit content
  into a customer-facing help path.
- Format + inline template: `references/manual-and-report.md`.

### Phase 4 — Internal E2E + Audit report
Produce the engineer/operator report.
- Every finding from Phase 2 with an evidence screenshot + severity + fix.
- The Phase 1 step table (step → expected → actual → pass/fail).
- Deploy notes (what shipped, bundle hash / commit, backup path, rollback).
- This is INTERNAL — keep it out of any customer help directory.
- Format + inline template: `references/manual-and-report.md`.

## REAL-MONEY / production safety (always on)

Before any change to a live money/auth/data path:
- **Backup first** (timestamped) and record the rollback command.
- **Verify with real data + real numbers**, then **restore to zero residue**
  (delete test rows, revert balances). Prove residue = 0 with a follow-up query.
- **Zero regression** — the unrelated paths that worked before must still work.
- Deploy surgically (patch the diverged file, don't overwrite whole files);
  syntax-check before restart; health-check after.
- Full rules + our EC2 / psql / pm2 patterns: `references/real-money-and-deploy.md`.

## How to use the bundled assets

- `scripts/e2e_probe.py` — copy + adapt: token injection, per-step screenshot,
  console/network capture, DB side-effect check.
- `references/*.md` — read the relevant one when you hit that phase.
- `templates/customer-manual.html` + `templates/audit-report.html` — start the
  two deliverables from these.

## Definition of done

You may only report a feature "done + verified" when:
1. Every Phase-1 step passed on the live environment (screenshots on file).
2. Phase-2 audit found zero open Unfinished / Leaked-code / Hidden-bug items
   (or the user explicitly accepted the remaining ones).
3. The customer manual + internal report exist and were shown to the user.
4. For money/data changes: test residue = 0 (proven), zero regression.

If any of these is false, say exactly what is unverified — never claim "done".
