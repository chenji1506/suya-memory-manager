#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
home=${HERMES_HOME:-"$HOME/.hermes"}
parent="$home/skills/maintenance"
target="$parent/suya-memory-manager"
[[ "$home" = /* && -d "$home" && ! -L "$target" ]] || exit 2
case ${1:-install} in
  install) [[ ! -e "$target" ]] || { echo "Already installed. Use --upgrade."; exit 2; };;
  --upgrade) [[ -f "$target/SKILL.md" ]] && grep -qx 'name: suya-memory-manager' "$target/SKILL.md" || exit 2;;
  *) exit 2;;
esac
python3 -B scripts/audit.py --help >/dev/null
mkdir -p "$parent" "$home/backups"
stage=$(mktemp -d "$parent/.stage.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir "$stage/scripts"
cp SKILL.md LICENSE README.md requirements.txt "$stage/"
cp scripts/audit.py "$stage/scripts/"
backup=''
if [[ -d "$target" ]]; then
  backup=$(mktemp -d "$home/backups/skill.XXXXXXXX")
  echo "Previous version: $backup/suya-memory-manager"
  mv -T "$target" "$backup/suya-memory-manager"
fi
if ! mv -T "$stage" "$target"; then
  if [[ -n "$backup" && ! -e "$target" ]]; then mv -T "$backup/suya-memory-manager" "$target"; fi
  exit 1
fi
trap - EXIT
echo "Installed: $target"
