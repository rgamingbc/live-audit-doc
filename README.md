# live-audit-doc

**A domain-agnostic [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill** that turns "I finished the code" into "I proved it works" — a repeatable post-development gate that live-tests a feature, hunts the defects tests miss, and writes the docs for you.

Works on **any** web/app project (SaaS, e-commerce, admin panels, internal tools). It ships the *method*; your project's own `CLAUDE.md` supplies the specifics (hosts, deploy, auth). Nothing here assumes a particular product or domain.

---

## Why use it (benefits)

Most "done" bugs slip through because unit tests check code in isolation, not the running system a real user touches. This skill catches the expensive ones:

- **Catches "fake success"** — the UI shows a success toast but the database never changed (e.g. the code wrote a field the ORM silently drops). The #1 bug this skill exists to catch.
- **Catches leaked raw code before your users do** — untranslated `i18n.keys`, un-rendered `{variables}`, debug logs, or stack traces shown in the UI.
- **Catches unfinished / unwired work** — placeholder data, buttons that don't call the API, endpoints that 404, tabs that render nothing.
- **Catches hidden bugs** — 500s, missing tenant/permission scoping (data leaking across users), auth gates that don't gate, missing idempotency (double-charge on retry).
- **Real-environment E2E, not mocks** — it drives the actual app with real auth (token injection, never fake-typed passwords) and verifies the datastore side-effect, not just the HTTP 200.
- **Produces two deliverables automatically** — a picture-rich **end-user manual** and an **internal audit report** with evidence screenshots.
- **Safe for money/auth/data changes** — enforces backup-first, verify-with-real-data, **zero test residue**, and **zero regression**.
- **A consistent QA gate for the whole team** — everyone (and every Claude session) runs the same 4-phase checklist, on every project.

---

## What it does (the 4 phases)

Run in order; each gates the next.

1. **E2E Live-Test** — drive the real environment step-by-step with token/session injection, screenshot every step, capture console + network errors, and verify the datastore side-effect for state-changing actions.
2. **Audit** — check three defect classes on every screen/endpoint touched: **Unfinished**, **Leaked raw code**, **Hidden bugs** (incl. fake success + cross-tenant leaks).
3. **End-user manual** — a picture-rich, professional, no-emoji, no-raw-code HTML manual from the verified run.
4. **Internal report** — an evidence-backed E2E + audit report (step table, findings by severity, fixes, deploy/rollback notes).

Full method + reusable Playwright skeleton + HTML templates are bundled (see [structure](#whats-inside)).

---

## Install

Skills under `~/.claude/skills/<name>/` are **auto-discovered by Claude Code in every project**.

```bash
# Global (recommended) — available in all projects/sessions on this machine:
git clone https://github.com/<owner>/live-audit-doc.git ~/.claude/skills/live-audit-doc

# Update later:
cd ~/.claude/skills/live-audit-doc && git pull
```

Project-scoped instead? Put it under `<your-repo>/.claude/skills/live-audit-doc/` and commit it with the project.

**Requirement** for the live-test scripts: Python Playwright —
`pip install playwright && playwright install chromium`.

---

## How to activate (trigger)

- **Automatic** — Claude invokes it based on `SKILL.md`'s `description`: right after you ship a feature, or when you say things like *"do E2E"*, *"live audit"*, *"verify this feature"*, *"is there any hidden bug"*, *"write a user manual"*, *"audit it properly"* (any language).
- **Manual** — type `/live-audit-doc`, or tell Claude to *"use the live-audit-doc skill"*.

---

## What's inside

```
live-audit-doc/
├── SKILL.md                         # entry: when-to-use + 4-phase workflow + Definition of Done
├── references/
│   ├── e2e-live-test.md             # token injection, per-step capture, datastore side-effect check
│   ├── audit-checklist.md           # 3 defect classes with generic failure signatures
│   ├── safe-change-and-deploy.md    # backup / patch-not-overwrite / verify / zero-residue (generic)
│   └── manual-and-report.md         # deliverable formats + rules
├── templates/
│   ├── customer-manual.html         # Phase-3 end-user manual skeleton
│   └── audit-report.html            # Phase-4 internal report skeleton
├── scripts/
│   └── e2e_probe.py                 # reusable Playwright E2E skeleton
├── install.sh                       # optional one-command install
└── README.md
```

---

## Design principle

> **Skill = method. Project = specifics.**
> This skill never assumes a domain. Anything project-specific — hosts, SSH, DB
> access, deploy/restart commands, auth shape, brand rules — belongs in **that
> project's own `CLAUDE.md` / runbook**, which the skill reads and follows.

## License

MIT — free to use, copy, and adapt.
