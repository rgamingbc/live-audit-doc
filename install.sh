#!/usr/bin/env bash
# Install the live-audit-doc skill globally (all Claude Code projects/sessions).
# Usage: bash install.sh
set -euo pipefail

SKILLS_DIR="${HOME}/.claude/skills"
NAME="live-audit-doc"
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${SKILLS_DIR}/${NAME}"

mkdir -p "${SKILLS_DIR}"

if [ "${SRC}" = "${DEST}" ]; then
  echo "Already installed at ${DEST} (running from the skills dir)."
  exit 0
fi

if [ -e "${DEST}" ]; then
  echo "!! ${DEST} already exists. Move/remove it first, or 'cd ${DEST} && git pull' to update."
  exit 1
fi

cp -R "${SRC}" "${DEST}"
echo "Installed ${NAME} -> ${DEST}"
echo "Claude Code will auto-discover it in every project. Invoke: /${NAME}"
