#!/usr/bin/env bash
# Pubblica sito/ di un commit sul server della landing, nel container arturo-sito (23/10/2026).
# Il server lo dice ARTURO_SITO_HOST, un nome di ssh: il ramo è pubblico e non lo scrive.
#
#   strumenti/pubblica.sh prepara <commit>   carica sito/ in _arrivo-<commit> e mostra cosa cambia;
#                                            rifiuta un commit che non è la punta di origin/landing-v2
#   strumenti/pubblica.sh applica <commit>   backup, copia, prova del servito, poi toglie _arrivo
#
# Fra i due passi si legge il diff: deve elencare solo i file attesi. Il pacchetto viene da
# `git archive`, quindi un file non committato non va mai online. Il container monta html/ per
# percorso: la cartella non si rinomina, si copia dentro. I *.json di html/ li scrive il server e
# restano. Il passo applica toglie la sua _arrivo solo dopo che html/ è identico al pacchetto e gli
# hash nel container tornano: Federico, 23/10/2026, "procedi su tutto" sulla pulizia del deploy.
#
# installa.sh: push su landing-v2 e pubblicazione vanno fatti di seguito (1/11/2026). /inizia/ fa
# confrontare a Claude lo script del sito con quello di raw.githubusercontent.com, che tiene la sua
# copia in cache per circa 5 minuti. Se i due file sono diversi, la pagina fa aspettare Claude 5
# minuti e riprovare una volta, poi lo ferma. Il passo applica rifà quel confronto alla fine.
set -euo pipefail

HOST=${ARTURO_SITO_HOST:?Scrivi in ARTURO_SITO_HOST il nome ssh del server della landing}
BASE=/mnt/user/appdata/arturo-sito
RADICE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
RAW_INSTALLA=https://raw.githubusercontent.com/stellakamikaze/arturo/landing-v2/sito/installa.sh
SITO_INSTALLA=https://arturo.stellakamikaze.org/installa.sh

uso() { echo "Uso: $0 prepara|applica <commit>" >&2; exit 2; }
[[ $# -eq 2 ]] || uso
passo=$1
commit=$(git -C "$RADICE" rev-parse --short=7 --verify "$2^{commit}" 2>/dev/null) || { echo "Non trovo il commit $2" >&2; exit 2; }
git -C "$RADICE" cat-file -e "$commit:sito" 2>/dev/null || { echo "Il commit $commit non ha sito/" >&2; exit 2; }
arrivo="$BASE/_arrivo-$commit"

case "$passo" in
  prepara)
    # Si pubblica solo la punta di origin/landing-v2 (1/11/2026): la pagina /inizia/ fa confrontare a
    # Claude installa.sh del sito con quello di raw.githubusercontent.com su landing-v2. Un commit che
    # non è la punta darebbe un falso allarme, o una copia che GitHub non mostra.
    git -C "$RADICE" fetch --quiet origin landing-v2 || { echo "Non riesco a leggere origin/landing-v2: mi fermo" >&2; exit 1; }
    pieno=$(git -C "$RADICE" rev-parse --verify "$commit^{commit}")
    punta=$(git -C "$RADICE" rev-parse --verify "origin/landing-v2^{commit}")
    [[ "$pieno" == "$punta" ]] || { echo "Il commit $commit non è la punta di origin/landing-v2 (${punta:0:7}): fai push, poi pubblica la punta" >&2; exit 1; }
    # Senza core.autocrlf=false, da Windows git archive scrive i fine riga CRLF: il 31/10/2026 il
    # pacchetto di 58d4cad aveva 28 file diversi dal servito invece di 4.
    git -C "$RADICE" -c core.autocrlf=false archive "$commit" sito | ssh "$HOST" "rm -rf '$arrivo' && mkdir -p '$arrivo' && tar -x -C '$arrivo'"
    echo "Caricato in $arrivo. Cosa cambia rispetto al servito (i *.json del server restano):"
    ssh "$HOST" "cd '$BASE' && diff -rq -x '*.json' html '_arrivo-$commit/sito'" || true
    # installa.sh è il file che le persone eseguono: si legge riga per riga, non solo come nome (18/11/2026).
    # Un push su landing-v2 con un token rubato passerebbe il confronto di /inizia/, che guarda lo stesso ramo.
    echo "installa.sh, righe cambiate rispetto al servito (niente sotto = uguale):"
    ssh "$HOST" "cd '$BASE' && diff -u html/installa.sh '_arrivo-$commit/sito/installa.sh'" || true
    echo "Se l'elenco è quello atteso: $0 applica $commit"
    echo "Fallo subito se cambia installa.sh: finché il sito e GitHub danno due file diversi, /inizia/ ferma le installazioni."
    ;;
  applica)
    ssh "$HOST" "test -d '$arrivo/sito'" || { echo "Manca $arrivo: lancia prima $0 prepara $commit" >&2; exit 1; }
    backup="backup-$(date +%Y-%m-%d-%H%M%S)-html-prima-di-$commit"
    # Un nome che c'è già farebbe copiare html/ dentro il backup vecchio: si ferma prima.
    ssh "$HOST" "cd '$BASE' && test ! -e '$backup' && cp -a html '$backup' && diff -rq html '$backup' >/dev/null" \
      || { echo "Il backup $backup non è uguale a html/: mi fermo prima di copiare" >&2; exit 1; }
    ssh "$HOST" "cd '$BASE' && rsync -a --delete --exclude '*.json' '_arrivo-$commit/sito/' html/ && diff -rq -x '*.json' html '_arrivo-$commit/sito'" \
      || { echo "html/ non è uguale al pacchetto dopo la copia: $arrivo resta per guardarci" >&2; exit 1; }
    # La prova del servito: gli hash di ogni file del commit, letti dentro il container.
    tmp=$(mktemp -d)
    git -C "$RADICE" -c core.autocrlf=false archive "$commit" sito | tar -x -C "$tmp"
    # Su Windows shasum scrive " *./file" (modo binario) invece di "  ./file": il sed accetta tutti e due.
    hash=$(cd "$tmp/sito" && find . -type f ! -name '*.json' -print0 | xargs -0 shasum -a 256 | sed -E 's#^([0-9a-f]{64}) [ *]\./#\1  /usr/share/nginx/html/#')
    rm -rf "$tmp"
    # sha256sum del container è quello di BusyBox: niente --quiet, le righe giuste finiscono con ": OK".
    fuori=$(printf '%s\n' "$hash" | ssh "$HOST" "docker exec -i arturo-sito sha256sum -c" 2>&1) \
      || { echo "Il servito non ha gli hash del commit: $arrivo resta" >&2; printf '%s\n' "$fuori" | grep -v ': OK$' >&2; exit 1; }
    n=$(printf '%s\n' "$hash" | grep -c .)
    [[ "$arrivo" =~ ^$BASE/_arrivo-[0-9a-f]{7,40}$ ]] || { echo "Percorso inatteso: $arrivo" >&2; exit 1; }
    ssh "$HOST" "rm -rf '$arrivo'"
    echo "Pubblicato $commit: $n file con gli hash giusti nel container. Backup in $BASE/$backup, $arrivo tolta."
    # Dal 19/11/2026 Cloudflare tiene in cache anche le pagine (Cache Rule, #6124): dopo la copia si svuota la
    # cache del nome della landing. Token con il permesso Cache Purge in un file 600, mai nella riga di comando.
    # Zona e percorso del token stanno in ~/.config/arturo/cf-purge.env (600) sulla macchina che pubblica.
    if [[ -z "${ARTURO_CF_ZONA:-}" && -r "$HOME/.config/arturo/cf-purge.env" ]]; then
      set -a; . "$HOME/.config/arturo/cf-purge.env"; set +a
    fi
    if [[ -n "${ARTURO_CF_ZONA:-}" && -r "${ARTURO_CF_PURGE_TOKEN_FILE:-}" ]]; then
      intestazione=$(mktemp)
      chmod 600 "$intestazione"
      printf 'Authorization: Bearer %s\n' "$(tr -d '\n' < "$ARTURO_CF_PURGE_TOKEN_FILE")" > "$intestazione"
      esito=$(curl -s -X POST -H @"$intestazione" -H "Content-Type: application/json" \
        --data '{"hosts":["arturo.stellakamikaze.org"]}' \
        "https://api.cloudflare.com/client/v4/zones/$ARTURO_CF_ZONA/purge_cache" || true)
      rm -f "$intestazione"
      if [[ "$esito" == *'"success":true'* ]]; then
        echo "Cache di Cloudflare svuotata per arturo.stellakamikaze.org."
      else
        echo "Attenzione: la cache di Cloudflare non si è svuotata. Svuotala dal pannello (Caching, Purge, Hostname)." >&2
      fi
    else
      echo "Attenzione: manca ARTURO_CF_ZONA o ARTURO_CF_PURGE_TOKEN_FILE, la cache di Cloudflare resta: le pagine nuove escono entro 5 minuti." >&2
    fi
    # Il confronto di /inizia/, lo stesso che fa Claude: avvisa e non blocca, la pubblicazione è fatta.
    if curl -fsSL "$RAW_INSTALLA" | cmp -s - <(curl -fsSL "$SITO_INSTALLA"); then
      echo "installa.sh: il sito e GitHub danno lo stesso file (UGUALE)."
    else
      echo "Attenzione: installa.sh del sito e quello di GitHub non sono ancora uguali. Se hai appena fatto push, è la cache di GitHub: ricontrolla fra 5 minuti. Intanto /inizia/ fa aspettare Claude 5 minuti e riprovare una volta." >&2
    fi
    # IndexNow (2/12/2026, #7083): il ping parte a mano, perché manda a Bing anche le pagine che non sono cambiate.
    echo "Per avvisare Bing e gli altri motori delle pagine cambiate: strumenti/indexnow.sh (oppure strumenti/indexnow.sh <url> ...)."
    ;;
  *) uso ;;
esac
