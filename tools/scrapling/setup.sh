#!/usr/bin/env bash
# setup.sh: installa Scrapling in un venv tutto suo (circa 300 MB).
# Il venv sta fra i dati della persona, in ~/.claude/data/scrapling/.venv: col plugin la cartella del codice
# cambia a ogni aggiornamento, e un venv lì dentro sparirebbe (review del 7/11/2026, finding 78). Un venv
# vecchio in tools/scrapling/.venv vale ancora. Solo il codice sta nel repository.
# Serve Python 3.10 o più recente. Con uv lo scarica uv; senza, usa il python3 del sistema o quello di Homebrew.
#   bash setup.sh             installa
#   bash setup.sh --controlla dice se scrape è già installato
set -eu
cd "$(dirname "$0")"
VENV="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/data/scrapling/.venv"
if [ "${1:-}" = "--controlla" ]; then
  # Un venv senza i pacchetti (installazione interrotta) non è un'installazione (lotto L10).
  for PY in "$VENV/bin/python" "$VENV/Scripts/python.exe" .venv/bin/python .venv/Scripts/python.exe; do
    [ -x "$PY" ] && "$PY" -c 'import scrapling, markdownify' 2>/dev/null && { echo "scrape già installato"; exit 0; }
  done
  echo "scrape non installato"
  exit 0
fi
# Versioni fissate, quelle provate da banco.sh: un rilascio nuovo su PyPI non entra da solo con un'installazione
# (review del 7/11/2026, finding 113). Si aggiornano a mano, dopo il banco.
PACCHETTI="scrapling[fetchers]==0.4.15 markdownify==1.2.3"
mkdir -p "$(dirname "$VENV")"
# L'installatore di uv lo mette in ~/.local/bin, che la shell di Claude non ha ancora nel PATH (segnalazione n. 85).
UV=$(command -v uv 2>/dev/null || true)
for c in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
  if [ -z "$UV" ] && [ -x "$c" ]; then UV="$c"; fi
done
if [ -n "$UV" ]; then
  "$UV" venv --clear --python 3.12 "$VENV"  # --clear: un venv già lì, anche a metà, non ferma il rilancio
  PY="$VENV/bin/python"; [ -x "$PY" ] || PY="$VENV/Scripts/python.exe"
  # shellcheck disable=SC2086
  "$UV" pip install --python "$PY" $PACCHETTI
else
  # Su un Mac il python3 del PATH può essere il 3.9 di sistema, con un Python nuovo di Homebrew accanto, fuori dal
  # PATH della shell di Claude (segnalazione n. 110). ARTURO_PYTHON_DOVE cambia le cartelle, per i banchi.
  PYTHON=""
  nuovo() { "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; }
  if nuovo python3; then PYTHON=python3; fi
  for d in ${ARTURO_PYTHON_DOVE-/opt/homebrew/bin /usr/local/bin}; do
    for v in python3 python3.14 python3.13 python3.12 python3.11 python3.10; do
      if [ -z "$PYTHON" ] && [ -x "$d/$v" ] && nuovo "$d/$v"; then PYTHON="$d/$v"; fi
    done
  done
  [ -n "$PYTHON" ] || {
    echo "Serve Python 3.10 o più recente (oppure uv, che lo scarica da solo)." >&2
    echo "SERVE_UV: ! curl -LsSf https://astral.sh/uv/install.sh | sh" >&2; exit 1; }
  "$PYTHON" -m venv "$VENV"
  PY="$VENV/bin/python"; [ -x "$PY" ] || PY="$VENV/Scripts/python.exe"
  # shellcheck disable=SC2086
  "$PY" -m pip install --quiet $PACCHETTI
fi
# Niente `scrapling install`: scarica i browser del livello stealth, che scrape non usa.
mkdir -p "$HOME/.local/bin"
if [ "$(pwd -P)" = "$(cd "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/tools/scrapling" 2>/dev/null && pwd -P)" ]; then
  ln -sf "$PWD/scrape" "$HOME/.local/bin/scrape" 2>/dev/null || true
else
  # Col plugin un link andrebbe nella cartella di una versione: il lanciatore legge il puntatore
  # che l'avvio riscrive (~/.claude/arturo/radice).
  rm -f "$HOME/.local/bin/scrape"
  printf '#!/bin/sh\nR="$(cat "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/arturo/radice" 2>/dev/null)"\nexec sh "${R:-%s}/tools/scrapling/scrape" "$@"\n' \
    "$(cd ../.. && pwd)" > "$HOME/.local/bin/scrape" && chmod +x "$HOME/.local/bin/scrape" || true
fi
echo "Fatto. Prova: bash $PWD/banco.sh"
echo "Comando: $PWD/scrape <url> --md  (oppure solo scrape, se ~/.local/bin è nel PATH)"
