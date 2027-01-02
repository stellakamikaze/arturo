#!/usr/bin/env bash
# SessionStart del plugin: mette nel contesto il metodo di Arturo (shared/metodo.md, strati F2, docs/prove-plugin.md).
# Un plugin non può portare un CLAUDE.md: il metodo arriva da qui, sotto i 10.000 caratteri che Claude Code
# passa al modello per ogni hook. È un hook a sé, non una riga di session-start.sh, perché il tetto vale per
# l'uscita di ogni hook e quella dell'avvio cresce con handoff e memoria.
# Col clone il metodo non scatta: settings.json non registra questo hook, e le regole stanno nel CLAUDE.md
# che la persona ha scritto con /setup (shared/setup-claude-md.md).
# Su resume il metodo è già nella trascrizione ripresa: una seconda copia costava circa 10.000 caratteri a ogni
# ripresa (revisione del 4/12/2026, rilievo n. 21). hooks.json registra l'hook solo per startup, clear e compact;
# il controllo sullo stdin vale anche se una versione di Claude Code ignora il matcher.
entrata=""
[ -t 0 ] || entrata="$(cat)"
if [[ "$entrata" =~ \"source\"[[:space:]]*:[[:space:]]*\"resume\" ]]; then
  exit 0
fi
CODICE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)" || exit 0
[ -f "$CODICE/shared/metodo.md" ] || exit 0
testo="$(cat "$CODICE/shared/metodo.md")"
# Read non espande le variabili: il percorso al codice arriva già risolto.
printf '%s\n' "${testo//\$ARTURO_CODICE/$CODICE}"
# Chi ha installato un kit riceve anche la regola che ne apre la guida per prima (bin/kit.py regola, #7984). Il file c'è
# solo per chi ne ha installato uno: gli altri non pagano né il processo né il testo.
ORSA="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
if [ -f "$ORSA/data/arturo-kit.json" ] && [ -f "$CODICE/bin/kit.py" ]; then
  kit="$(python3 "$CODICE/bin/kit.py" regola 2>/dev/null </dev/null)" || kit=""
  [ -z "$kit" ] || printf '\n%s\n' "$kit"
fi
exit 0
