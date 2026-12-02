#!/usr/bin/env bash
# Avvisa i motori che usano IndexNow (Bing, Yandex, Seznam, Naver) delle pagine cambiate, dopo
# `strumenti/pubblica.sh applica` (2/12/2026, #7083). Un ping basta per tutti: api.indexnow.org lo
# gira agli altri. La chiave è il file sito/<chiave>.txt, online dal 4/11/2026.
#
#   strumenti/indexnow.sh                 avvisa di tutte le pagine della sitemap
#   strumenti/indexnow.sh <url> [<url>]   avvisa solo di queste
#   strumenti/indexnow.sh --prova         stampa la richiesta senza mandarla
#
# Prima di mandare, lo script controlla che il sito serva la chiave: senza, IndexNow rifiuta il ping.
set -euo pipefail

HOST=arturo.stellakamikaze.org
RADICE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
CHIAVE=ada583481df362294aa16228ca3e1bc1
[[ -f "$RADICE/sito/$CHIAVE.txt" ]] || { echo "Manca sito/$CHIAVE.txt" >&2; exit 1; }

prova=0
if [[ "${1:-}" == "--prova" ]]; then prova=1; shift; fi

if [[ $# -gt 0 ]]; then
  indirizzi=("$@")
else
  indirizzi=()
  while IFS= read -r riga; do indirizzi+=("$riga"); done \
    < <(grep -o '<loc>[^<]*</loc>' "$RADICE/sito/sitemap.xml" | sed -E 's#</?loc>##g')
  indirizzi+=("https://$HOST/llms.txt" "https://$HOST/llms-full.txt")
fi
for u in "${indirizzi[@]}"; do
  [[ "$u" == "https://$HOST/"* ]] || { echo "Non è un indirizzo di $HOST: $u" >&2; exit 2; }
done

lista=$(printf '"%s",' "${indirizzi[@]}")
corpo=$(printf '{"host":"%s","key":"%s","keyLocation":"https://%s/%s.txt","urlList":[%s]}' \
  "$HOST" "$CHIAVE" "$HOST" "$CHIAVE" "${lista%,}")

if [[ $prova -eq 1 ]]; then
  echo "$corpo"
  exit 0
fi

servita=$(curl -fsS "https://$HOST/$CHIAVE.txt" | tr -d '\r\n' || true)
[[ "$servita" == "$CHIAVE" ]] || { echo "Il sito non serve la chiave $CHIAVE.txt: pubblica prima" >&2; exit 1; }

codice=$(curl -sS -o /dev/null -w '%{http_code}' -X POST "https://api.indexnow.org/indexnow" \
  -H "Content-Type: application/json; charset=utf-8" --data "$corpo")
# 200 = ricevuto, 202 = ricevuto e la chiave è ancora da verificare: tutti e due vanno bene.
case "$codice" in
  200|202) echo "IndexNow: ${#indirizzi[@]} indirizzi mandati (HTTP $codice)." ;;
  *) echo "IndexNow ha risposto HTTP $codice: il ping non è passato" >&2; exit 1 ;;
esac
