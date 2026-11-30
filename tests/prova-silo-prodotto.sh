#!/bin/bash
# Prova del silo prodotto (PROGETTO.md, sezione Parti): un'installazione pulita come una persona nuova.
#
#   bash tests/prova-silo-prodotto.sh [installatore ...] [--tieni]
#
# Ogni installatore è un URL o un file. Senza argomenti prova quello che il sito serve oggi.
# Per ognuno: HOME nuova e vuota, installatore lanciato come lo lancia Claude Code, poi gli hook di
# SessionStart della forma installata (plugin: hooks.json; copia: settings.json) con l'input di un
# avvio vero. Il rapporto dice forma, versione, esiti e tempi, e gli avvisi che la persona nuova
# riceve nella prima risposta. La ~/.claude vera non si tocca: HOME e USERPROFILE spostate, config
# git globale finta, git fermo alla HOME finta, telemetria spenta. Il login di Claude Code non c'è
# nella HOME finta: /setup e la prima risposta del modello restano fuori dalla prova.
# Nata il 30/11/2026 dal prototipo del silo prodotto (#6870). Exit 0 se ogni installazione e ogni
# hook escono a 0, 1 altrimenti. Bash 3.2 (macOS) e Git Bash su Windows.
set -u
SITO_INSTALLA="https://arturo.stellakamikaze.org/installa.sh"
TIENI=0
FONTI=()
for a in "$@"; do
  case "$a" in
    --tieni) TIENI=1 ;;
    -h|--help) sed -n 2,15p "$0"; exit 0 ;;
    *) FONTI+=("$a") ;;
  esac
done
[ ${#FONTI[@]} -eq 0 ] && FONTI=("$SITO_INSTALLA")

# Il claude della persona resta raggiungibile anche con la HOME finta.
CLAUDE_BIN=$(command -v claude 2>/dev/null || true)
CLAUDE_DIR=""
[ -n "$CLAUDE_BIN" ] && [ -x "$CLAUDE_BIN" ] && CLAUDE_DIR=$(dirname "$CLAUDE_BIN")
[ -z "$CLAUDE_DIR" ] && [ -x "$HOME/.local/bin/claude" ] && CLAUDE_DIR="$HOME/.local/bin"

ms() { python3 -c 'import time; print(int(time.time()*1000))'; }

# Le variabili di una sessione aperta puntano alla config vera: fuori, per ogni processo della prova.
pulito() {
  local h="$1"; shift
  env -i PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin${CLAUDE_DIR:+:$CLAUDE_DIR}" \
    HOME="$h" USERPROFILE="$h" TMPDIR="${TMPDIR:-/tmp}" LANG="${LANG:-it_IT.UTF-8}" TERM=dumb \
    GIT_CONFIG_GLOBAL="$h/.gitconfig" GIT_CONFIG_NOSYSTEM=1 GIT_CEILING_DIRECTORIES="$(dirname "$h")" \
    DO_NOT_TRACK=1 ARTURO_TELEMETRIA=0 ARTURO_BANCHI_AVVIO=0 "$@"
}

ESITO=0
N=0
HOMES=()
pulisci() { [ "$TIENI" = 1 ] || for h in ${HOMES[@]+"${HOMES[@]}"}; do rm -rf "$h"; done; }
trap pulisci EXIT
for FONTE in "${FONTI[@]}"; do
  N=$((N + 1))
  H=$(mktemp -d "${TMPDIR:-/tmp}/silo-prodotto.XXXX")
  HOMES+=("$H")
  mkdir -p "$H/lavoro"
  echo "== installazione $N: $FONTE"
  case "$FONTE" in
    http*) curl -fsSL "$FONTE" -o "$H/installa.sh" || { echo "FAIL: scaricamento"; ESITO=1; continue; } ;;
    *) cp "$FONTE" "$H/installa.sh" || { echo "FAIL: file assente"; ESITO=1; continue; } ;;
  esac
  T0=$(ms)
  (cd "$H/lavoro" && pulito "$H" bash "$H/installa.sh" < /dev/null > "$H/installa.log" 2>&1)
  RC=$?
  echo "installatore: exit $RC in $(( ($(ms) - T0) / 1000 )) s"
  grep -E '^(MANCA|FAIL|ERRORE)' "$H/installa.log"
  if [ "$RC" != 0 ]; then tail -5 "$H/installa.log"; ESITO=1; continue; fi

  RADICE=$(ls -d "$H"/.claude/plugins/cache/arturo/arturo/*/ 2>/dev/null | head -1)
  RADICE=${RADICE%/}
  if [ -n "$RADICE" ]; then
    FORMA=plugin; HOOKS="$RADICE/hooks/hooks.json"
  elif [ -d "$H/.claude/.git" ]; then
    FORMA=copia; RADICE="$H/.claude"; HOOKS="$H/.claude/settings.json"
  else
    echo "FAIL: né plugin né copia in $H/.claude"; ESITO=1; continue
  fi
  if [ "$FORMA" = plugin ]; then
    VERSIONE=$(basename "$RADICE")
  else
    VERSIONE=$(pulito "$H" git -C "$RADICE" describe --tags --exact-match HEAD 2>/dev/null || echo "?")
  fi
  echo "forma: $FORMA · versione: $VERSIONE"

  # Primo avvio: gli hook di SessionStart in ordine, con l'input che Claude Code passa a startup.
  IN='{"session_id":"silo-prodotto-prova","transcript_path":"'"$H"'/t.jsonl","cwd":"'"$H"'/lavoro","hook_event_name":"SessionStart","source":"startup"}'
  python3 -c '
import json, sys
d = json.load(open(sys.argv[1]))
for g in d.get("hooks", {}).get("SessionStart", []):
    for h in g.get("hooks", []):
        print(h["command"])' "$HOOKS" > "$H/avvio.cmd"
  : > "$H/avvio.out"
  while IFS= read -r CMD; do
    T0=$(ms)
    (cd "$H/lavoro" && printf '%s' "$IN" | pulito "$H" CLAUDE_PLUGIN_ROOT="$RADICE" \
      CLAUDE_PROJECT_DIR="$H/lavoro" bash -c "$CMD" >> "$H/avvio.out" 2> "$H/avvio.err")
    RC=$?
    echo "hook: exit $RC in $(( $(ms) - T0 )) ms · $CMD"
    [ "$RC" = 0 ] || { head -3 "$H/avvio.err"; ESITO=1; }
  done < "$H/avvio.cmd"

  # Gli avvisi per la prima risposta: le righe in maiuscolo che chiedono a Claude di dire una cosa
  # alla persona. Le istruzioni fisse (CONTEXT, RUOLI, SEGNALA) non contano.
  grep -E '^[A-Z][A-Z ]+:' "$H/avvio.out" \
    | grep -iE 'prima risposta|dillo alla persona|diglielo|chiediglielo' | cut -d: -f1 > "$H/avvisi.txt"
  echo "avvisi per la prima risposta: $(wc -l < "$H/avvisi.txt" | tr -d ' ') · $(tr '\n' ' ' < "$H/avvisi.txt")"
  [ "$TIENI" = 1 ] && echo "HOME della prova: $H"
done
exit "$ESITO"
