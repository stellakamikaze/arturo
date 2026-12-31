#!/bin/bash
# /inizio FASE 0: controlla gli aggiornamenti di Arturo e sincronizza la config dal repository della persona.
#
# Sta su disco e non dentro /inizio (2/12/2026, revisione del 10/11 rilievo INI-4): il blocco pesava 4,3 KB
# e si caricava a ogni avvio, anche in rotazione. /inizio lo lancia con una riga sola.
#
# Non applica mai gli aggiornamenti di Arturo: li controlla e li segnala. I rilasci firmati si installano da
# soli alla chiusura della sessione, gli altri li applica /aggiorna dopo il sì (Impegno 2 del README). Se
# origin è un repository della persona (/setup FASE 7), sincronizza quello: sono le sue macchine.
#
# Il codice (aggiornamenti.py, aggiorna-applica.sh, controlla-config.py) sta accanto a questo script: nel clone è
# ~/.claude, col plugin è la cartella del plugin. I dati restano sempre in ~/.claude.
#
# Esito: rc 1 solo con CONFIG ROTTA, rc 0 altrimenti (anche con la rete giù: lo dice una riga).
# Uso: bash ~/.claude/bin/sync-config.sh

CODICE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)"
ORSA="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"   # la cartella della persona (#7416)
[ -n "$CODICE" ] || CODICE="$ORSA"

# Col plugin il codice sta fuori da ~/.claude, che non è il repository di Arturo: niente git, l'aggiornamento
# si controlla sul catalogo firmato (review del 7/11/2026, finding 76).
PLUGIN=0
[ "$(cd "$CODICE" 2>/dev/null && pwd -P)" != "$(cd "$ORSA" 2>/dev/null && pwd -P)" ] && PLUGIN=1
if [ "$PLUGIN" = 1 ]; then
  VERIFICA=$(python3 "$CODICE/bin/aggiornamenti.py" plugin --verifica 2>&1); FIRMA=$?
  case "$FIRMA" in
    0) case "$VERIFICA" in *"GIÀ AGGIORNATO"*) ;; *"DA RIMETTERE"*) echo "ARTURO: la copia del plugin non è come il rilascio firmato: /aggiorna la reinstalla e la controlla" ;; *"A MANO:"*) echo "ARTURO: c'è la versione $(printf '%s\n' "$VERIFICA" | tail -1) — hai scelto gli aggiornamenti a mano: /aggiorna ti mostra cosa arriva e la installa dopo il tuo sì" ;; *) echo "ARTURO: c'è la versione $(printf '%s\n' "$VERIFICA" | tail -1) — i rilasci firmati si installano da soli alla chiusura, o subito con /aggiorna" ;; esac ;;
    3) echo "ARTURO: possibile compromissione: non aggiornare, segnala a chi mantiene Arturo ($(printf '%s\n' "$VERIFICA" | tail -1))" ;;
    4) echo "ARTURO: questo computer non sa controllare la firma dei rilasci (servono git 2.34 e OpenSSH 8.2): Arturo non si aggiorna finché non li aggiorni. Non è un problema di sicurezza" ;;
    *) echo "Config sync: controllo aggiornamenti non riuscito: $(printf '%s\n' "$VERIFICA" | tail -1)" ;;
  esac
else
ORIGIN_URL=$(git -C "$ORSA" remote get-url origin 2>/dev/null || echo "")
# Senza una risposta vale come Arturo: si scarica e basta, e niente si applica senza la firma (#8042).
case "$(printf '%s' "$ORIGIN_URL" | python3 "$CODICE/hooks/radici.py" di-arturo 2>/dev/null)" in
  altro*) ORIGIN_ARTURO=0 ;;
  *) ORIGIN_ARTURO=1 ;;
esac
# Il ramo sync dei dati di passaggio (docs/ramo-sync.md), solo su un computer migrato (.git-sync/HEAD): senza, i dati
# delle altre macchine arrivavano solo al primo push (revisione del 22/11/2026, passo 11, #6483).
ramo_sync() {
  [ -f "$ORSA/.git-sync/HEAD" ] && [ -f "$CODICE/bin/sync_transito.py" ] || return 0
  SYNC_TRANSITO_CLAUDE="$ORSA" python3 "$CODICE/bin/sync_transito.py" "$@" 2>&1 | grep -v '^[[:space:]]*$' | tail -2
  return 0
}
export GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o BatchMode=yes"
# Un fetch che non può scrivere in .git (FETCH_HEAD) non è la rete: di solito è la sandbox dei comandi,
# che su macOS dà "Operation not permitted" e su Linux "Read-only file system" (segnalazione n. 127).
fetch_fallito() {
  [ -n "$1" ] && printf '%s\n' "$1"
  case "$1" in
    *"Operation not permitted"*|*"Read-only file system"*)
      echo "Config sync: $2: git non può scrivere in ~/.claude/.git. Di solito è la sandbox dei comandi: lancia lo script fuori dalla sandbox.${3:+ $3}" ;;
    *) echo "Config sync: $2 (rete?).${3:+ $3}" ;;
  esac
}
if [ -z "$ORIGIN_URL" ]; then
  # Senza origin il fetch dava un errore di git e la colpa alla rete (rilievo INI-5).
  echo "Config sync: nessun remote origin: sync saltato"
elif [ "$ORIGIN_ARTURO" = 1 ]; then
  USCITA=$(git -C "$ORSA" fetch --quiet --tags origin main 2>&1) || fetch_fallito "$USCITA" "controllo aggiornamenti non riuscito"
else
  # Gli archivi della persona non fermano il pull, come in bin/aggiorna-applica.sh (segnalazione n. 14).
  MODIFICATI=$(git -C "$ORSA" status --porcelain --untracked-files=no -- . ':(exclude)data/handoffs' ':(exclude)data/todo' ':(exclude)data/memory' | cut -c4-)
  if [ -n "$MODIFICATI" ]; then
    echo "Config sync: non ho scaricato dal tuo repository. Questi file della config hanno modifiche non ancora salvate con un commit:"
    printf '%s\n' "$MODIFICATI" | sed 's/^/  /'
    echo "Config sync: non ho toccato niente. Le salva /fine, poi il prossimo /inizio scarica."
    ramo_sync --dopo-il-pull "$(git -C "$ORSA" rev-parse HEAD 2>/dev/null)"  # main resta fermo, handoff e note no
  elif ! USCITA=$(git -C "$ORSA" fetch --quiet origin main 2>&1); then
    fetch_fallito "$USCITA" "non riesco a scaricare dal tuo repository" "Non ho toccato niente."
  else
    # Il rebase gira in una copia di prova: ~/.claude cambia solo con un risultato integro.
    APPLICA=$(mktemp)
    cp "$CODICE/bin/aggiorna-applica.sh" "$APPLICA" 2>/dev/null
    if [ ! -s "$APPLICA" ]; then
      echo "Config sync: manca bin/aggiorna-applica.sh, non ho scaricato. Non ho toccato niente."
    else
      HEAD_PRIMA=$(git -C "$ORSA" rev-parse HEAD 2>/dev/null)
      ramo_sync --prima-del-pull main
      SYNC_OUTPUT=$(bash "$APPLICA" "$ORSA" sync origin/main 2>&1)
      case $? in
        0) printf '%s\n' "$SYNC_OUTPUT" | grep -q '^APPLICATO' && echo "Config sync: scaricate le modifiche delle tue altre macchine." ;;
        1) echo "Config sync: il sync dal tuo repository non è riuscito. La config è com'era prima."
           printf '%s\n' "$SYNC_OUTPUT" ;;
        *) echo "Config sync: il sync dal tuo repository non è riuscito, e NON sono riuscito a riportare la config a prima."
           printf '%s\n' "$SYNC_OUTPUT" ;;
      esac
      # Anche col sync di main fermo: toglie il segno "pull in corso" e rimette i file spostati per il pull.
      ramo_sync --dopo-il-pull "$HEAD_PRIMA"
    fi
    rm -f "$APPLICA"
  fi
fi
git -C "$ORSA" remote get-url upstream >/dev/null 2>&1 && git -C "$ORSA" fetch --quiet --tags upstream main 2>&1
# Conta solo l'ultimo tag firmato (bin/aggiornamenti.py firmato): i commit di main dopo il tag non si applicano mai.
TAG=$(python3 "$CODICE/bin/aggiornamenti.py" firmato 2>/dev/null); FIRMA=$?
if [ "$FIRMA" = 0 ]; then
  BEHIND=$(git -C "$ORSA" rev-list --count "HEAD..$TAG" 2>/dev/null || echo 0)
  [ "${BEHIND:-0}" -gt 0 ] && echo "ARTURO: c'è la versione $TAG — i rilasci firmati si installano da soli alla chiusura, o subito con /aggiorna"
elif [ "$FIRMA" = 3 ]; then
  echo "ARTURO: possibile compromissione: non aggiornare, segnala a chi mantiene Arturo (l'ultimo rilascio non ha una firma valida)"
elif [ "$FIRMA" = 4 ]; then
  echo "ARTURO: questo computer non sa controllare la firma dei rilasci (servono git 2.34 e OpenSSH 8.2): Arturo non si aggiorna finché non li aggiorni. Non è un problema di sicurezza"
fi
fi
python3 "$CODICE/hooks/controlla-config.py" --quiet || exit 1
exit 0
