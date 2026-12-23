#!/usr/bin/env bash
# cleanup-stale-plugins.sh: disinstalla i plugin installati che enabledPlugins non nomina più.
# Si può rilanciare senza danni. Serve dopo una sincronizzazione fra macchine: l'elenco dei plugin
# installati (plugins/installed_plugins.json) resta locale, settings.json viaggia.
#
# Non tocca (A9, revisione del 20/11/2026: fino al 22/11 li disinstallava):
# - un plugin spento ("nome": false in enabledPlugins): la persona l'ha spento, non l'ha tolto;
# - un plugin nominato solo in settings.local.json;
# - Arturo (arturo@...), anche spento: senza, la persona perde guardie e comandi;
# - un plugin installato solo per un progetto (scope project o local): lo attiva la config del progetto.
#
# Uso: --dry-run elenca e stampa il comando, senza toccare niente (lo usa /system-audit);
#      --yes disinstalla senza chiedere; senza opzioni chiede conferma.
# Exit: 0 fatto o niente da fare, 1 settings.json assente o illeggibile.

set -euo pipefail

# Plugin installati che enabledPlugins non nomina, né accesi né spenti
STALE=$(python3 -I - <<'PYEOF'
import json, os, sys
# La config in uso, la stessa su cui agisce claude plugin uninstall (revisione del 12/12/2026)
base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
settings = os.path.join(base, "settings.json")
locale = os.path.join(base, "settings.local.json")
installed = os.path.join(base, "plugins", "installed_plugins.json")
try:
    with open(settings, encoding="utf-8-sig") as f:
        nominati = set(json.load(f).get("enabledPlugins", {}))
except (OSError, ValueError, AttributeError) as e:
    print("ERRORE: settings.json assente o illeggibile: %s" % e, file=sys.stderr)
    sys.exit(1)
try:
    with open(locale, encoding="utf-8") as f:
        nominati |= set(json.load(f).get("enabledPlugins", {}))
except (OSError, ValueError, AttributeError):
    pass  # settings.local.json è facoltativo
if not os.path.exists(installed):
    sys.exit(0)  # nessun plugin installato: niente da pulire
try:
    with open(installed, encoding="utf-8") as f:
        plugins = json.load(f).get("plugins", {})
except (OSError, ValueError, AttributeError) as e:
    print("ERRORE: installed_plugins.json illeggibile: %s" % e, file=sys.stderr)
    sys.exit(1)

def di_progetto(voci):
    """Vero se ogni installazione è legata a un progetto: la attiva la config di quel progetto."""
    if not isinstance(voci, list) or not voci:
        return False
    return all(isinstance(v, dict) and v.get("scope") in ("project", "local") for v in voci)

for p in sorted(plugins):
    if p in nominati or p.startswith("arturo@") or di_progetto(plugins[p]):
        continue
    print(p)
PYEOF
)
# Python su Windows chiude le righe con \r: senza toglierlo il nome passato a uninstall ha uno spazio in coda (16/10/2026)
STALE=$(printf '%s\n' "$STALE" | tr -d '\r')

if [ -z "$STALE" ]; then
  echo "Nessun plugin da togliere: settings.json nomina tutti gli installati."
  exit 0
fi

echo "Plugin installati che settings.json non nomina più:"
echo "$STALE" | sed 's/^/  - /'
echo ""

if [ "${1:-}" = "--dry-run" ]; then
  echo "Prova a vuoto: niente rimosso. Per rimuoverli: bash $(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/cleanup-stale-plugins.sh --yes"
  exit 0
fi

if [ "${1:-}" != "--yes" ]; then
  read -p "Li disinstallo? [s/N] " -n 1 -r
  echo
  [[ ! $REPLY =~ ^[SsYy]$ ]] && { echo "Annullato."; exit 0; }
fi

while IFS= read -r plugin; do
  [ -z "$plugin" ] && continue
  echo "-> disinstallo $plugin"
  claude plugin uninstall "$plugin" 2>&1 | tail -1
done <<< "$STALE"

echo ""
echo "Fatto."
