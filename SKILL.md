---
name: live-audit-doc
description: >-
  Domain-agnostic post-development verification + documentation gate. Use AFTER
  building or changing ANY user-facing feature — a page, a form, a list/table, a
  dashboard, an API endpoint, an admin action, an auth or payment flow, in any
  kind of app — to PROVE it actually works in the real (production-like)
  environment and to produce two deliverables. Runs 4 phases: (1) E2E live-test
  every step in the real environment with token/session injection (never
  fake-typing passwords) + per-step screenshots + console/network capture;
  (2) audit for three defect classes — UNFINISHED work (placeholders, TODO,
  mock/example URLs, buttons that don't call the API, endpoints that 404);
  LEAKED raw code (raw i18n keys shown as text, un-rendered {vars}, debug logs,
  stack traces, wrong-brand/locale leaks); and HIDDEN bugs (500s, missing
  tenant/permission scoping, "fake success" where the UI says OK but the
  datastore never changed, empty-string-vs-NULL on unique columns, missing
  idempotency); (3) generate a picture-rich end-user manual (screenshots +
  step-by-step, professional wording, no emoji, no raw code); (4) generate an
  internal E2E + Audit report with evidence screenshots and prioritized fixes.
  Enforces safety for irreversible / high-stakes changes (money, auth, stored
  data): back up first, verify against real data, leave zero test residue, zero
  regression. Trigger when the user says (any language): "做 E2E", "E2E test",
  "live audit", "live test", "使用說明書 / 用戶手冊", "圖文報告", "user manual",
  "verify this feature", "confirm it works", "有冇 bug / 有冇隱藏 BUG",
  "有冇未完成 / 有冇 raw key / 有冇 code 出現", "test every step", "audit 清楚",
  or right after shipping any change that real users or important data depend on.
---

# Live Audit & Document

A repeatable, **project-agnostic** post-development gate: after code is written,
prove it works in the real environment, hunt the defects unit tests miss, and
turn the run into two deliverables — an **end-user manual** and an **internal
audit report**.

> Core belief: *"compiles" and "looks done" are not "works".* The value here is
> catching the gap between what the code **claims** and what the running system
> **actually does** — especially **fake success** (a success message while the
> datastore never changed) and **leaked raw code** (an untranslated `i18n.key`
> or an un-rendered `{var}` shown to a real user).

This skill is domain-neutral. Anything specific to a given project — its hosts,
deploy commands, DB access, auth shape, brand rules — lives in **that project's
own CLAUDE.md / config**, not here. Read the project's CLAUDE.md first and apply
its conventions; this skill supplies the *method*, the project supplies the
*specifics*.

## When to run

Run this the moment a feature/change is "code-complete", BEFORE telling the user
it's done. Also run it when the user reports a bug, or asks to "audit",
"verify", or produce a manual/report. If the change touches money, auth, or
important stored data, running this is mandatory, not optional.

Skip only for pure-internal changes with no user-observable surface and no data
effect (a comment, a doc, a build-script tweak).

## The 4 phases (run in order; each gates the next)

### Phase 1 — E2E Live-Test every step
Drive the REAL environment (production or a production-like host), not a mock.
- **Auth by token/session injection, never fake passwords.** Get a token via
  the real login API (or mint one with the app's session secret), inject it
  (cookie + localStorage / whatever the app uses), then load the authed page.
  Automating a user's password entry is forbidden.
- **Walk every step a real user takes**, in order. One assertion per step.
- **Capture at every step**: screenshot, console errors, failed network calls.
- **For state-changing flows, verify the SIDE EFFECT in the datastore**, not
  just the UI response. A 200 + success toast is not proof; the record must
  actually have changed.
- Pattern + reusable Playwright skeleton: `references/e2e-live-test.md`,
  `scripts/e2e_probe.py`.

### Phase 2 — Audit the three defect classes
For every screen/endpoint touched, check all three. Confirm against the live
run + the datastore — never trust the code's own claim.

1. **Unfinished** — placeholders, `TODO`/`FIXME`, `mock`/`example.com`/`/mock/`
   URLs, buttons that `console.log` instead of calling an API, frontend calls to
   routes that 404 (never mounted / wrong path), tabs that render nothing, a UI
   whose backend was never built.
2. **Leaked raw code** — raw i18n keys shown as text, un-interpolated
   `{var}` / `{{var}}`, debug output / stack traces in the UI, and
   wrong-brand / wrong-locale / other-tenant content shown to a user.
3. **Hidden bugs** — HTTP 500 (e.g. a query literal not in the DB enum, an ORM
   attribute in the wrong case, a JOIN on a non-existent column, a mismatched
   `GROUP BY`), **missing tenant/permission scoping** (endpoint returns other
   users'/tenants' data), **fake success** (handler returns success but never
   wrote to the store — e.g. writing a field the ORM silently drops),
   empty-string-vs-NULL traps on UNIQUE columns, and missing idempotency
   (double-apply on retry/concurrency).
- Full checklist with generic failure signatures: `references/audit-checklist.md`.

### Phase 3 — End-user manual (picture-rich)
Produce a user-facing manual for what was verified.
- Real screenshots from Phase 1, step-by-step, in the user's language.
- **Professional wording, NO emoji, NO raw code / API paths / SQL / JSON.**
- HTML the user can open in a browser. Never publish internal audit content into
  a user-facing help path.
- Format + template: `references/manual-and-report.md`, `templates/customer-manual.html`.

### Phase 4 — Internal E2E + Audit report
Produce the engineer/operator report.
- Every Phase-2 finding with an evidence screenshot + severity + fix.
- The Phase-1 step table (step → expected → actual → pass/fail).
- Deploy notes (what shipped, version/commit, backup path, rollback).
- INTERNAL — keep it out of any user-facing help directory.
- Format + template: `references/manual-and-report.md`, `templates/audit-report.html`.

## Safety for irreversible / high-stakes changes (always on)

Before any change to a live money / auth / stored-data path:
- **Back up first** (timestamped) and record the rollback command.
- **Verify with real data + real numbers**, then **restore to zero residue**
  (delete test rows, revert any values you nudged). Prove residue = 0 with a
  follow-up query.
- **Zero regression** — paths that worked before must still work.
- Deploy carefully (patch only what changed; syntax-check before restart;
  health-check after).
- Generic principles: `references/safe-change-and-deploy.md`. Host/DB/deploy
  specifics: the **project's own CLAUDE.md**.

## Definition of done

Report a feature "done + verified" ONLY when:
1. Every Phase-1 step passed on the live environment (screenshots on file).
2. Phase-2 audit found zero open items in all three classes (or the user
   explicitly accepted the remaining ones).
3. The end-user manual + internal report exist and were shown to the user.
4. For money/data changes: test residue = 0 (proven), zero regression.

If any is false, state exactly what is unverified — never claim "done".
