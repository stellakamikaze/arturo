#!/usr/bin/env bash
# review-prep.sh: prepara la revisione con più agenti della config, che gira sul workflow salvato
# revisione-aree (shared/workflow/LEGGIMI.md).
#
# Le ricerche le fa questo script, prima: gli agenti partono dai file che scrive, e lavorano anche
# dove Bash è negato.
#
#   bash ~/.claude/skills/system-audit/review-prep.sh <cartella-di-uscita> [dal AAAA-MM-GG]
#
# Scrive in <cartella>: config-log.txt, touched-files.txt, gone-files.txt, git-status.txt,
# root-ls.txt, tree.txt, ignored-root.txt, grep-index.txt, e args.json: gli argomenti del workflow
# già pronti, con le aree di aree-config.json (accanto a questo script). Stampa i conteggi.
# Exit 1 se manca la cartella di uscita o se args.json non si scrive. Col plugin ~/.claude non è un repository git: i quattro file della
# storia (config-log, touched-files, gone-files, git-status) portano una riga SENZA GIT, gli altri si scrivono.
#
# I termini dell'indice grep: un elenco neutro qui sotto, più le righe del file facoltativo
# ~/.claude/arturo/review-termini.local (una parola o un'espressione per riga, fuori da git).
# Lì vanno i nomi che solo tu sai riconoscere: un servizio dismesso, un tuo vecchio percorso.
set -u
OUT="${1:-}"; DAL="${2:-$(date -v-21d +%Y-%m-%d 2>/dev/null || date -d '21 days ago' +%Y-%m-%d)}"
[ -n "$OUT" ] || { echo "uso: $0 <cartella-di-uscita> [dal AAAA-MM-GG]"; exit 1; }
H="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
mkdir -p "$OUT"
# I dati della persona (todo, handoff, memoria, telemetria) non sono config: restano fuori.
ESCL=(':!data' ':!projects' ':!personale')

if git -C "$H" rev-parse --git-dir >/dev/null 2>&1; then
  git -C "$H" log --since="$DAL" --pretty='=== %h %ad %s' --date=short --stat=160 -- . "${ESCL[@]}" > "$OUT/config-log.txt"
  git -C "$H" log --since="$DAL" --name-only --pretty=format: -- . "${ESCL[@]}" | sort -u | grep -v '^$' > "$OUT/touched-files.txt"
  while IFS= read -r f; do [ -e "$H/$f" ] || echo "GONE $f"; done < "$OUT/touched-files.txt" > "$OUT/gone-files.txt"
  git -C "$H" status --short > "$OUT/git-status.txt"
else
  # Col plugin la config non ha una storia git (SK-5): la revisione legge il resto e lo dice.
  for f in config-log touched-files gone-files git-status; do
    echo "SENZA GIT: $H non è un repository git, la storia della config non c'è" > "$OUT/$f.txt"
  done
  echo "SENZA GIT: $H non è un repository git, salto log e stato"
fi
ls -la "$H" > "$OUT/root-ls.txt"
(cd "$H" && ls -R skills commands agents hooks bin shared tests tools docs output-styles workflows 2>/dev/null | grep -v '^$') > "$OUT/tree.txt"
(cd "$H" && git check-ignore -v $(ls -A) 2>/dev/null) > "$OUT/ignored-root.txt"

# Indice grep: credenziali lette a mano, percorsi fissi di una sola macchina, exit code letti dopo
# una pipe, timeout che su un Mac senza coreutils non esiste, segnaposti rimasti nel codice.
TERMINI='cat ~/.claude/data/credentials|/(Users|home)/[A-Za-z0-9._-]+/|C:\\Users\\|PIPESTATUS|(^|[^-])timeout [0-9]|\bTODO\b|\bFIXME\b'
DOVE=(CLAUDE.md README.md settings.json commands skills agents hooks bin shared tests tools docs output-styles workflows)
cerca() { (cd "$H" && grep -rnIE "$@" "${DOVE[@]}" 2>/dev/null | grep -v '/node_modules/\|/\.venv/\|/__pycache__/' | cut -c1-240); }
{
  cerca "$TERMINI"
  # I termini tuoi, senza distinguere maiuscole e minuscole.
  # ~/.claude/arturo/review-termini.local; finché manca vale il vecchio, accanto a questo script.
  LOCALE="$H/arturo/review-termini.local"
  [ -f "$LOCALE" ] || LOCALE="$(dirname "$0")/review-termini.local"
  if [ -f "$LOCALE" ]; then
    MIEI=$(grep -vE '^[[:space:]]*(#|$)' "$LOCALE" | paste -sd '|' -)
    [ -n "$MIEI" ] && cerca -i "$MIEI"
  fi
} | sort -u > "$OUT/grep-index.txt"

# Gli argomenti di revisione-aree. Radice, periodo e file preparati li sa solo questo script: lo script del
# workflow non vede né il disco né l'ambiente. Prima la sessione li ricopiava a mano nella chiamata, e con
# CLAUDE_CONFIG_DIR i revisori aprivano un'altra config (13/12/2026, #7523, T10).
RADICE="$(cd "$H" && pwd)"
OGGI="$(date +%Y-%m-%d)"
COMMIT="$(git -C "$H" rev-parse --short HEAD 2>/dev/null || true)"
python3 -I - "$(dirname "$0")/aree-config.json" "$OUT" "$RADICE" "$DAL" "$OGGI" "$COMMIT" <<'PY' || { echo "ERRORE: args.json non scritto"; exit 1; }
import json
import os
import sys

aree, out, radice, dal, oggi, commit = sys.argv[1:7]
with open(aree, encoding="utf-8") as f:
    fisse = json.load(f)
out = os.path.abspath(out)
nomi = ["config-log", "touched-files", "gone-files", "git-status", "root-ls", "tree", "ignored-root", "grep-index"]
args = {
    "radice": radice.replace("\\", "/"),
    "cosa": "la config di Claude Code, con le modifiche dal %s al %s" % (dal, oggi),
    "data": oggi,
    "vincoli": "sola-lettura",
    "vincoli_in_piu": fisse["vincoli_in_piu"],
    "digest": [os.path.join(out, n + ".txt").replace("\\", "/") for n in nomi],
    "aree": fisse["aree"],
}
if commit:
    args["commit"] = commit
with open(os.path.join(out, "args.json"), "w", encoding="utf-8") as f:
    json.dump(args, f, ensure_ascii=False, indent=1)
    f.write("\n")
PY
echo "CONFIG: $RADICE"
echo "ARGS: $OUT/args.json"
for f in config-log touched-files gone-files git-status root-ls tree ignored-root grep-index; do
  printf '%-14s %6s righe\n' "$f" "$(wc -l < "$OUT/$f.txt" | tr -d ' ')"
done
echo "dal: $DAL · cartella: $OUT"
