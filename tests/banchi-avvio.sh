#!/usr/bin/env bash
# Banchi rapidi delle guardie, lanciati in background da session-start.sh al massimo ogni 12 ore.
#
# Il gate completo (tests/verifica-allineamento.sh) chiede Claude Code, Chrome e un Python
# vecchio: non gira sul computer di chi usa Arturo. Questi banchi invece provano solo le
# guardie, con python3 e bash: se una guardia si rompe su questo computer (un Python diverso,
# un file cambiato a mano, una pipe che su Windows non e' in UTF-8), l'esito resta scritto: lo legge
# /diagnosi, e con la telemetria accesa arriva a chi mantiene Arturo. Alla persona l'avvio non lo dice
# (3/11/2026).
#
# Lavora su una copia dei soli file tracciati di ~/.claude (modifiche comprese), in una
# cartella temporanea: i banchi copiano il repo piu' volte, e ~/.claude puo' pesare giga.
# Scrive l'esito in ~/.claude/cache/banchi-ultimo-esito.txt:
#   riga 1: VERDE o ROSSO
#   riga 2: riepilogo
#   righe seguenti: i banchi rossi
# Uso: bash ~/.claude/tests/banchi-avvio.sh  (esce 1 se un banco e' rosso)

CLAUDE_DIR="${ARTURO_DIR:-$HOME/.claude}"
CACHE="$CLAUDE_DIR/cache"
ESITO="$CACHE/banchi-ultimo-esito.txt"
BANCHI="test-block-dangerous-falsi-positivi.py test-web-egress-guard.py test_guardie_minori.py test_guardie_involucri.py test_guardie_unite.py test_heredoc.py test_heredoc_confini.py test_hook_utf8.py test_lavoro_proprio_2026_10_31.py test_revisione_2026_11_01.py test_revisione_2026_11_07.py"

mkdir -p "$CACHE" || exit 1
LAVORO=$(mktemp -d "${TMPDIR:-/tmp}/arturo-banchi.XXXXXX") || exit 1
trap 'rm -rf "$LAVORO"' EXIT
COPIA="$LAVORO/claude"
mkdir -p "$COPIA"

# Solo i file tracciati, con le modifiche non salvate. Senza git: le cartelle che servono ai banchi.
if git -C "$CLAUDE_DIR" rev-parse --git-dir >/dev/null 2>&1; then
  git -C "$CLAUDE_DIR" ls-files -z | (cd "$CLAUDE_DIR" && tar --null -T - -cf - 2>/dev/null) | tar -xf - -C "$COPIA" 2>/dev/null
  # I file di Arturo: quelli del punto in cui la config si è staccata da Arturo. La base la sceglie solo
  # hooks/deriva.py --base (upstream/main se c'è un remote upstream, altrimenti origin/main): dal 21/11/2026
  # la scelta non sta più scritta due volte (#6216). Un hook che la persona ha scritto per sé non è una
  # guardia di Arturo: test_hook_utf8.py lo salta. L'11/11/2026 U08 era rosso su un hooks/notifica-focus.sh
  # personale, che chi mantiene Arturo non può correggere. Senza base l'elenco manca e U08 giudica tutto.
  BASE_ARTURO=$(python3 -B "$CLAUDE_DIR/hooks/deriva.py" --base "$CLAUDE_DIR" 2>/dev/null)
  if [ -n "$BASE_ARTURO" ] \
     && git -C "$CLAUDE_DIR" ls-tree -r --name-only "$BASE_ARTURO" > "$LAVORO/file-arturo.txt" 2>/dev/null \
     && [ -s "$LAVORO/file-arturo.txt" ]; then
    export ARTURO_FILE_ARTURO="$LAVORO/file-arturo.txt"
  fi
else
  # Senza git non c'è una base: ARTURO_FILE_ARTURO resta vuota e test_hook_utf8.py giudica anche gli hook
  # personali. Un hook scritto dalla persona può dare il rosso, come prima del #5383.
  for parte in hooks tests bin settings.json .gitignore; do
    [ -e "$CLAUDE_DIR/$parte" ] && cp -R "$CLAUDE_DIR/$parte" "$COPIA/" 2>/dev/null
  done
fi

# I banchi non devono rilanciare se stessi da una session-start di prova.
export ARTURO_BANCHI_AVVIO=0 ARTURO_TELEMETRIA=0 PYTHONDONTWRITEBYTECODE=1
# Gli hook di prova non scrivono lo stato sul terminale della sessione che si apre (11/12/2026).
unset HC_TERMINAL_ID CLAUDE_JOB_DIR CLAUDE_CODE_SESSION_ID
TMPDIR_ORIGINALE="${TMPDIR:-/tmp}"
export TMPDIR="$LAVORO"

rossi=""
n=0
# Una config che non porta i banchi di Arturo (il plugin non li installa, una config personale ha il suo tests/)
# non ha niente da provare qui: l'esito è SALTATO, non ROSSO, e non parte telemetria (20/11/2026: ROSSO a ogni
# avvio su una config senza i banchi). Se ne manca solo una parte resta ROSSO, come voleva il finding 92.
presenti=0
for banco in $BANCHI; do
  [ -f "$COPIA/tests/$banco" ] && presenti=$((presenti + 1))
done
if [ "$presenti" -eq 0 ]; then
  printf 'SALTATO\nnessun banco delle guardie in questa installazione (%s)\n' "$(date '+%Y-%m-%d %H:%M')" > "$ESITO"
  exit 0
fi
for banco in $BANCHI; do
  n=$((n + 1))
  # Un banco dell'elenco che manca nella copia è rosso col suo nome: saltato, il controllo delle guardie si
  # spegneva e l'esito restava VERDE, anche con zero banchi (review del 7/11/2026, finding 92).
  if [ ! -f "$COPIA/tests/$banco" ]; then
    rossi="${rossi}${banco}: manca nella copia dei file tracciati
"
    continue
  fi
  python3 -B "$COPIA/tests/$banco" --repo "$COPIA" > "$LAVORO/esito.txt" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    motivo=$(grep -m1 -E 'AssertionError|Error' "$LAVORO/esito.txt" | cut -c1-160)
    rossi="${rossi}${banco}: ${motivo:-rc $rc}
"
  fi
done

[ "$n" -gt 0 ] || rossi="banchi-avvio.sh: elenco dei banchi vuoto
"
if [ -n "$rossi" ]; then
  # Dal 3/11/2026 la persona non lo sente: il rosso parte da solo verso chi mantiene Arturo, con la
  # telemetria (evento banchi, il nome del banco), solo quando l'elenco dei rossi cambia. La telemetria
  # spenta dalla persona resta spenta: la decide bin/telemetria.py. I banchi qui sopra girano con
  # ARTURO_TELEMETRIA=0, che vale per loro e non per questa chiamata.
  nomi=$(printf '%s' "$rossi" | sed 's/:.*//' | sort)
  prima=$(sed -n '3,$p' "$ESITO" 2>/dev/null | sed 's/:.*//' | sort)
  TELEMETRIA="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)/bin/telemetria.py"
  if [ "$nomi" != "$prima" ] && [ -f "$TELEMETRIA" ]; then
    for nome in $nomi; do
      env -u ARTURO_TELEMETRIA TMPDIR="${TMPDIR_ORIGINALE:-/tmp}" python3 -B "$TELEMETRIA" registra banchi "$nome" >/dev/null 2>&1
    done
  fi
  quanti=$(printf '%s' "$rossi" | grep -c .)
  printf 'ROSSO\n%s banchi delle guardie rossi su %s (%s)\n%s' "$quanti" "$n" "$(date '+%Y-%m-%d %H:%M')" "$rossi" > "$ESITO"
  exit 1
fi
printf 'VERDE\n%s banchi delle guardie verdi (%s)\n' "$n" "$(date '+%Y-%m-%d %H:%M')" > "$ESITO"
exit 0
