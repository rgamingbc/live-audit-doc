# live-audit-doc

A Claude Code **skill**: a repeatable post-development gate that (1) E2E
live-tests every step in the real environment, (2) audits for three defect
classes (unfinished work / leaked raw code / hidden bugs incl. "fake success"),
(3) generates a picture-rich customer manual, and (4) generates an internal
E2E + audit report — with REAL-MONEY safety (backup, verify real data, zero
residue, zero regression) baked in.

## What's inside

```
live-audit-doc/
├── SKILL.md                         # entry: when-to-use + 4-phase workflow + DoD
├── references/
│   ├── e2e-live-test.md             # token injection, per-step capture, DB side-effect check
│   ├── audit-checklist.md           # 3 defect classes w/ real failure signatures
│   ├── safe-change-and-deploy.md    # backup / patch-not-overwrite / verify / zero-residue (generic)
│   └── manual-and-report.md         # deliverable formats + rules
├── templates/
│   ├── customer-manual.html         # Phase-3 customer manual skeleton
│   └── audit-report.html            # Phase-4 internal report skeleton
├── scripts/
│   └── e2e_probe.py                 # reusable Playwright E2E skeleton
├── install.sh                       # one-command global install
└── README.md
```

## Install (global — available in every project / session)

Skills placed under `~/.claude/skills/<name>/` are auto-discovered by Claude Code
in **all** projects. To install this one on any machine:

**Option A — clone the repo directly into the skills dir:**
```bash
git clone https://github.com/<you>/live-audit-doc.git ~/.claude/skills/live-audit-doc
```

**Option B — run the installer** (copies/symlinks into `~/.claude/skills/`):
```bash
bash install.sh          # from a clone of this repo
```

**Update later:**
```bash
cd ~/.claude/skills/live-audit-doc && git pull
```

Project-scoped instead of global? Put it under `<repo>/.claude/skills/live-audit-doc/`.

## Publish it to Git (share it)

This folder is just files, so it's a normal repo:
```bash
cd ~/.claude/skills/live-audit-doc
git init && git add -A && git commit -m "live-audit-doc skill"
git remote add origin https://github.com/<you>/live-audit-doc.git
git push -u origin main
```
Teammates then install via Option A/B above. (You can also keep many skills in
one "skills monorepo" — one folder per skill — and clone the whole thing into
`~/.claude/skills/`.)

## How it triggers

Claude auto-invokes it based on `SKILL.md`'s `description` — e.g. after you ship
a feature, or when you say "做 E2E / live audit / 使用說明書 / 有冇隱藏 BUG /
verify this feature / audit 清楚". You can also invoke it explicitly: type
`/live-audit-doc` (or ask Claude to use the `live-audit-doc` skill).

## Notes

- `scripts/e2e_probe.py` needs Python Playwright: `pip install playwright &&
  playwright install chromium`.
- The skill is **project-agnostic** — it supplies the *method*. Project-specific
  details (hosts, SSH, DB client, deploy/restart commands, auth shape, brand
  rules) belong in **that project's own CLAUDE.md / runbook**; the skill reads
  and applies those. Nothing here assumes any particular product or domain.
