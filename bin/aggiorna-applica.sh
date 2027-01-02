#!/usr/bin/env bash
# Applica un aggiornamento di Arturo senza mai scrivere un conflitto nei file in uso (12/10/2026).
#
# Claude Code legge settings.json e gli hook mentre lavora: un merge fatto dentro ~/.claude, anche
# se annullato subito dopo, ci lascia i marcatori di conflitto per un attimo, o per sempre se il
# comando si interrompe. Qui il merge (o il rebase) gira in una copia di prova a parte, una
# `git worktree` dentro la cartella .git (git status non la vede, e un riavvio non la svuota come
# la cartella temporanea). Si controlla la config sulla copia, e solo un risultato
# integro arriva in ~/.claude con `git reset --keep`, che non sovrascrive mai un file suo.
#
# /aggiorna non lancia questo file dalla copia installata: lo legge dalla versione in arrivo
# (`git show <ref>:bin/aggiorna-applica.sh`). Così una correzione a questa procedura protegge già
# l'aggiornamento che la porta.
#
# Uso:
#   aggiorna-applica.sh <radice> merge  <ref>   con un repository suo come origin, Arturo è upstream
#   aggiorna-applica.sh <radice> rebase <ref>   con Arturo come origin
#   aggiorna-applica.sh <radice> sync   <ref>   /inizio dal suo repository: un rebase che non si
#                                               registra, perché non è un aggiornamento di Arturo
#   aggiorna-applica.sh <radice> concludi       dopo aver risolto i conflitti nella copia di prova
#   aggiorna-applica.sh <radice> scarta         toglie la copia di prova in attesa, solo col sì della persona
#   aggiorna-applica.sh <radice> indietro       /aggiorna indietro: annulla l'ultimo aggiornamento registrato,
#                                               coi commit successivi della persona rifatti nella copia di prova
#
# Un conflitto di un aggiornamento di Arturo si risolve da solo (3/11/2026): vince il file del rilascio, e la
# versione della persona va in personale/conflitti/<data>/ (risolvi_nella_orsa). Restano da risolvere con
# la persona settings.json, i CLAUDE.md e i conflitti del sync.
#
# Righe d'esito, la prima parola è quella che conta:
#   APPLICATO                   l'aggiornamento è in ~/.claude e la config è integra
#   GIÀ AGGIORNATO              niente da applicare
#   APPLICAZIONE NON PARTITA    ~/.claude non è stata toccata (modifiche non salvate, config già rotta)
#   APPLICAZIONE ANNULLATA      ~/.claude è com'era prima; con CONFLITTO la copia di prova aspetta
#   SCARTATA / NIENTE DA SCARTARE  esiti di scarta
#   TORNATO INDIETRO / NIENTE DA ANNULLARE / RITORNO ANNULLATO  esiti di indietro (~/.claude com'era
#                               prima con RITORNO ANNULLATO)
#   RIPRISTINO NON RIUSCITO     ~/.claude è rimasta a metà: fermarsi
# Uscita: 0 applicato o niente da fare, 1 non applicato, 2 ripristino non riuscito.
set -u

RADICE=${1:?radice mancante}
MODO=${2:?modo mancante: merge, rebase, sync, concludi, scarta o indietro}
REF=${3:-}
cd "$RADICE" || { echo "APPLICAZIONE NON PARTITA: non trovo $RADICE"; exit 1; }
export GIT_TERMINAL_PROMPT=0 GIT_EDITOR=true
# Senza un nome e un'email di git, rebase e merge si fermano appena c'è un commit della persona da rifare, anche quello
# che Arturo fa da sé per salvare settings.json: ogni chiusura provava, falliva e non lo spiegava (24/12/2026, #7749).
# Su Windows git non ricava l'email dal nome del computer, quindi il caso è comune. L'identità di riserva è quella scelta
# in /setup (bin/identita-git.sh), poi quella di Arturo; vale solo qui, e un commit della persona tiene il suo autore.
if ! git var GIT_COMMITTER_IDENT >/dev/null 2>&1 || ! git var GIT_AUTHOR_IDENT >/dev/null 2>&1; then
  RISERVA_NOME=$(git config --file arturo/git-identita user.name 2>/dev/null)
  RISERVA_EMAIL=$(git config --file arturo/git-identita user.email 2>/dev/null)
  export GIT_COMMITTER_NAME="${RISERVA_NOME:-Arturo}" GIT_COMMITTER_EMAIL="${RISERVA_EMAIL:-arturo@localhost}"
  export GIT_AUTHOR_NAME="$GIT_COMMITTER_NAME" GIT_AUTHOR_EMAIL="$GIT_COMMITTER_EMAIL"
fi
STATO=$(git rev-parse --git-path arturo-aggiorna-copia)  # dentro .git: git status non lo vede mai
# Le copie di prova stanno anche loro dentro .git: una copia con un conflitto può aspettare giorni
# il lavoro di chi lo risolve, e la cartella temporanea si svuota da sola (15/10/2026).
CASA_COPIE="$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)/arturo-aggiorna"

nuova_copia() {  # $1 = il commit di partenza. Imposta LAVORO e COPIA, esce 1 se non riesce
  mkdir -p "$CASA_COPIE" 2>/dev/null
  LAVORO=$(mktemp -d "$CASA_COPIE/copia.XXXXXX" 2>/dev/null) || return 1
  COPIA="$LAVORO/copia"
  git worktree add -q --detach "$COPIA" "$1" >/dev/null 2>&1 && return 0
  rm -rf "$LAVORO"
  return 1
}

controlla() {  # la config della cartella $1, col controllo della versione in arrivo se c'è
  local c="$1/hooks/controlla-config.py"
  [ -f "$c" ] || c="$RADICE/hooks/controlla-config.py"
  [ -f "$c" ] || return 0
  # Uno script che in ~/.claude c'è ma non è tracciato non arriva nella copia di prova, e resta in ~/.claude dopo
  # l'applicazione: per la copia vale presente (finding 17 del 7/11/2026).
  ARTURO_RIPIEGO="$RADICE" python3 "$c" --quiet "$1" >/dev/null
}

mostra_problemi() {  # le righe di controlla per la cartella $1, rientrate
  ARTURO_RIPIEGO="$RADICE" python3 "$RADICE/hooks/controlla-config.py" "$1" 2>/dev/null | sed 's/^/  /'
}

togli_copia() {
  [ -n "${1:-}" ] || return 0
  git -C "$1" merge --abort >/dev/null 2>&1
  git -C "$1" rebase --abort >/dev/null 2>&1
  git worktree remove --force "$1" >/dev/null 2>&1
  # Si cancella solo una cartella delle copie di prova, mai un percorso letto male dal registro (7/11/2026):
  # con uno spazio nella HOME ("C:/Users/Mario Rossi") il registro letto a parole dava "C:/Users/Mario",
  # e il rm -rf della sua cartella madre cancellava C:/Users.
  # Con TIENI_LAVORO la cartella resta: tiene le sole copie dei file della persona che non sono arrivate in
  # personale/conflitti (#5099, 10/11/2026). Si toglie solo la copia di prova.
  local cartella
  cartella=$(dirname "$1")
  case "$cartella" in
    */..|*/../*) ;;
    "$CASA_COPIE"/copia.*) [ "$(basename "$1")" = copia ] && [ -z "${TIENI_LAVORO:-}" ] && rm -rf "$cartella" ;;
  esac
  git worktree prune >/dev/null 2>&1
}

# Il registro della copia in attesa è una riga: <copia> <commit di prima> <modo> <data>. Il percorso della
# copia può avere spazi, quindi si legge da destra: gli altri campi non ne hanno mai (7/11/2026).
leggi_stato() {  # imposta S_COPIA, S_PRIMA, S_MODO e S_NATA; esce 1 se il registro non c'è
  local riga=""
  [ -f "$STATO" ] || return 1
  IFS= read -r riga < "$STATO" || [ -n "$riga" ] || return 1
  riga=${riga%$'\r'}
  S_COPIA=$riga S_PRIMA="" S_MODO="" S_NATA=""
  if [[ $riga =~ ^(.+)\ ([0-9a-f]{40,64})\ ([a-z]+)\ ([^\ ]+)$ ]]; then
    S_COPIA=${BASH_REMATCH[1]} S_PRIMA=${BASH_REMATCH[2]} S_MODO=${BASH_REMATCH[3]} S_NATA=${BASH_REMATCH[4]}
  elif [[ $riga =~ ^(.+)\ ([0-9a-f]{40,64})$ ]]; then
    S_COPIA=${BASH_REMATCH[1]} S_PRIMA=${BASH_REMATCH[2]}
  fi
  [ -n "$S_COPIA" ]
}

salva_in_attesa() {  # $1 = la copia, $2 = la ref, $3 = la patch. Esce 1 se il salvataggio non è completo
  # Tutti i file della copia in un commit suo, sopra i commit già fatti lì dentro: anche i file nuovi, quelli che
  # .gitignore salta (personale/) e i binari. Fino al 31/12/2026 restava solo la patch di "git diff HEAD", che dei file
  # nuovi teneva il nome e dei binari niente, e poi la copia si cancellava (#8042). L'indice è a parte: quello della
  # copia non cambia, e un salvataggio che non riesce la lascia com'era.
  local indice prima albero salvato
  indice="$(dirname "$1")/indice-salvataggio"
  prima=$(git -C "$1" rev-parse HEAD 2>/dev/null) || return 1
  rm -f "$indice"
  GIT_INDEX_FILE="$indice" git -C "$1" read-tree "$prima" 2>/dev/null \
    && GIT_INDEX_FILE="$indice" git -C "$1" add -A -f -- . >/dev/null 2>&1 \
    && albero=$(GIT_INDEX_FILE="$indice" git -C "$1" write-tree 2>/dev/null) \
    && salvato=$(git -C "$1" commit-tree "$albero" -p "$prima" -m "copia di prova in attesa, salvata da Arturo" 2>/dev/null) \
    && git update-ref "$2" "$salvato" 2>/dev/null \
    && git -C "$1" status --short > "$3" 2>/dev/null && echo >> "$3" \
    && git -C "$1" diff --binary --no-ext-diff --no-textconv "$prima" "$salvato" >> "$3" 2>/dev/null
  local esito=$?
  rm -f "$indice"
  return $esito
}

segna_esito() {  # $1 = applicato|conflitto|fallito|scartato, $2 = il modo. Un evento della telemetria di
  # Arturo (bin/telemetria.py): dice se gli aggiornamenti arrivano integri. Il sync fra le macchine
  # della persona non è un aggiornamento di Arturo e non si conta. Non fallisce mai.
  # Un'installazione dell'aggiornamento automatico (bin/aggiornamenti.py) si conta come automatico.
  [ "${2:-}" = sync ] && return 0
  local esito="$1"
  [ "$esito" = applicato ] && [ "${ARTURO_AGGIORNA_AUTOMATICO:-}" = 1 ] && esito=automatico
  [ -f "$RADICE/bin/telemetria.py" ] && python3 "$RADICE/bin/telemetria.py" registra aggiorna "$esito" >/dev/null 2>&1
  return 0
}

segna_conflitti() {  # $1 = il modo, $2 = i file in conflitto, uno per riga. Dopo un conflitto escono i loro
  # percorsi dentro Arturo come righe `file:` della deriva, così il riepilogo dice quale file blocca
  # (20/10/2026, #3589). Dal 24/10/2026 passano dal filtro unico di telemetria.py (percorso_pubblico):
  # esce solo un file versionato nel ref di Arturo che arriva, ogni altro diventa `file:altro`. Prima
  # bastava la forma, e un conflitto su skills/clienti-rossi/SKILL.md mandava il nome del cliente. Un
  # telemetria.py di prima non conosce `conflitti` e non registra niente. Non fallisce mai.
  [ "${1:-}" = sync ] && return 0
  [ -f "$RADICE/bin/telemetria.py" ] || return 0
  printf '%s\n' "$2" | head -20 | python3 "$RADICE/bin/telemetria.py" conflitti "$REF" "$RADICE" >/dev/null 2>&1
  return 0
}

# Gli archivi della persona (handoff, todo, memoria) non fermano l'applicazione (segnalazione n. 14,
# 26/10/2026). /fine li salva solo verso un remote privato: con Arturo come origin un handoff già
# tracciato, tolto dalla retention, restava una modifica non salvata e l'aggiornamento non partiva più.
# Il controllo vale per ogni modo. In rebase Arturo non li versiona: `git reset --keep` lascia com'è
# ogni file che l'aggiornamento non cambia. In merge e sync li versiona il repository della persona, e
# un commit in arrivo (un handoff scritto su un'altra macchina) può cambiare un archivio con modifiche
# non salvate: lì `git reset --keep` si rifiuta, e porta_dentro risponde APPLICAZIONE ANNULLATA con
# ~/.claude com'era. Il /fine dopo salva l'archivio, e l'applicazione riparte.
# La fonte della lista: le copie in session-start.sh, /inizio, /aggiorna, /fine e README le controlla CP04.
ARCHIVI_PERSONALI=(':(exclude)data/handoffs' ':(exclude)data/todo' ':(exclude)data/memory')

modificati() {  # i file tracciati con modifiche non salvate, archivi della persona esclusi
  git status --porcelain --untracked-files=no -- . "${ARCHIVI_PERSONALI[@]}" | cut -c4-
}

pulita() {  # ~/.claude senza modifiche non salvate
  [ -z "$(modificati)" ]
}

# Le modifiche della persona ai comandi di Arturo che l'aggiornamento cambia vanno in personale/
# (15/10/2026): il comando torna quello di Arturo e non va in conflitto, le sue righe restano sue e
# Claude le legge quando lancia il comando. Tutto succede nella copia di prova, con personale.py della
# versione in arrivo: in ~/.claude i file personali arrivano solo con un risultato integro (porta_dentro).
# Con un repository suo come origin, personale/ viaggia fra le sue macchine solo se quel repository è
# privato (/fine): se non lo è, o non si sa, non si sposta niente e resta il conflitto di sempre.
# ORSA_VIAGGIA: 0 se personale/ non viaggia fra le macchine della persona (il sync, o un suo repository non
# privato come origin). Allora l'Orsa non riceve niente, e un conflitto resta suo (3/11/2026).
orsa_viaggia() {  # $1 = il modo. Imposta ORSA_VIAGGIA e VISIBILITA; concludi la chiama col modo della copia
  ORSA_VIAGGIA=1
  VISIBILITA=""
  if [ "$1" = sync ]; then
    ORSA_VIAGGIA=0
  elif [ "$1" = merge ]; then
    # Al massimo 20 secondi: un gh appeso teneva fermo l'aggiornamento fino al timeout di aggiornamenti.py, e poi
    # restava orfano (lotto L10). perl c'è su macOS e in Git per Windows; senza, gh parte senza tetto.
    if command -v perl >/dev/null 2>&1; then
      VISIBILITA=$(perl -e 'alarm 20; exec @ARGV' gh repo view "$(git remote get-url origin 2>/dev/null)" --json visibility -q .visibility 2>/dev/null)
    else
      VISIBILITA=$(gh repo view "$(git remote get-url origin 2>/dev/null)" --json visibility -q .visibility 2>/dev/null)
    fi
    [ "$VISIBILITA" = PRIVATE ] || ORSA_VIAGGIA=0
  fi
}
orsa_viaggia "$MODO"
separa_nella_copia() {
  if [ "$MODO" = merge ]; then
    local vis=$VISIBILITA
    if [ "$vis" != PRIVATE ]; then
      echo "  NON SEPARATO: il tuo repository della config non risulta privato (${vis:-visibilità sconosciuta}), e personale/ non viaggerebbe fra le tue macchine. Le tue modifiche ai comandi restano dove sono."
      return 0
    fi
  fi
  git show "$REF:bin/personale.py" > "$LAVORO/personale.py" 2>/dev/null || cp bin/personale.py "$LAVORO/personale.py" 2>/dev/null || return 0
  mkdir -p "$COPIA/personale" && copia_personale "$RADICE" "$COPIA" 2>/dev/null
  ARTURO_RADICE="$COPIA" python3 -I "$LAVORO/personale.py" separa --verso "$REF" > "$LAVORO/separa" 2>&1
  local rc=$?
  sed 's/^/  /' "$LAVORO/separa"
  [ $rc = 0 ] && [ -z "$(git -C "$COPIA" status --porcelain --untracked-files=no)" ]
}

# I file personali sono due tipi: <comando>.md per i comandi e <hook>.sh per gli hook di sessione.
# Fino al 17/10/2026 viaggiavano solo i .md, e le aggiunte agli hook spostate si perdevano (#3519).
copia_personale() {  # $1 = da, $2 = verso
  local f
  for f in "$1"/personale/*.md "$1"/personale/*.sh; do
    [ -f "$f" ] || continue
    mkdir -p "$2/personale" && cp "$f" "$2/personale/" || return 1
  done
}

riporta_personale() {  # i file personali della copia di prova, solo dopo un'applicazione riuscita
  [ -n "${COPIA:-}" ] && [ -d "$COPIA/personale" ] || return 0
  copia_personale "$COPIA" "$RADICE"
}

# I conflitti vanno nell'Orsa (3/11/2026). In un aggiornamento di Arturo, un file che va in conflitto prende
# la versione del rilascio, e la versione della persona finisce in personale/conflitti/<data>/, fuori da git,
# con differenze.patch: le sue modifiche rispetto al punto in cui si era staccata da Arturo. Prima un
# conflitto lasciava la copia di prova in attesa, e ogni aggiornamento dopo si fermava lì finché la persona
# non lanciava /aggiorna. Restano conflitti veri, da risolvere con la persona: settings.json (dopo
# unisci-settings.py) e i CLAUDE.md, che sono suoi, e ogni conflitto del sync fra le sue macchine.
CONFLITTI_ORSA=""
salva_della_persona() {  # $1 = il file in conflitto. Copia la versione della persona (quella di $PRIMA)
  local f=$1 dest="$LAVORO/conflitti/$1" base
  grep -qxF -- "$f" "$LAVORO/conflitti/FILE.txt" 2>/dev/null && return 0
  mkdir -p "$LAVORO/conflitti" && printf '%s\n' "$f" >> "$LAVORO/conflitti/FILE.txt" || return 1
  if git cat-file -e "$PRIMA:$f" 2>/dev/null; then
    mkdir -p "$(dirname "$dest")" && git show "$PRIMA:$f" > "$dest" || return 1
  fi
  base=$(git merge-base "$PRIMA" "$REF" 2>/dev/null)
  [ -n "$base" ] && git diff "$base" "$PRIMA" -- "$f" >> "$LAVORO/conflitti/differenze.patch" 2>/dev/null
  return 0
}

da_risolvere_a_mano() {  # $1 = l'elenco dei file in conflitto: c'è un file che resta alla persona?
  local f
  while IFS= read -r f; do
    case "$f" in settings.json|CLAUDE.md|CLAUDE.local.md|*/CLAUDE.md) return 0 ;; esac
  done <<< "$1"
  return 1
}

in_corso() {  # un rebase o un merge fermo nella copia di prova
  [ -d "$(git -C "$COPIA" rev-parse --git-path rebase-merge)" ] || [ -d "$(git -C "$COPIA" rev-parse --git-path rebase-apply)" ] \
    || git -C "$COPIA" rev-parse -q --verify MERGE_HEAD >/dev/null 2>&1
}

risolvi_nella_orsa() {  # esce 0 se nella copia non resta nessun conflitto e merge o rebase sono conclusi
  [ "$ORSA_VIAGGIA" = 0 ] && return 1
  local giri=0 f lista
  while :; do
    lista=$(git -C "$COPIA" diff --name-only --diff-filter=U)
    if [ -z "$lista" ]; then
      in_corso || return 0
      # Un commit della persona rimasto vuoto dopo la risoluzione: il rebase lo salta.
      git ${UNISCI[@]+"${UNISCI[@]}"} -C "$COPIA" rebase --skip >/dev/null 2>&1 || return 1
      continue
    fi
    giri=$((giri + 1)); [ "$giri" -le 50 ] || return 1
    da_risolvere_a_mano "$lista" && return 1
    while IFS= read -r f; do
      [ -n "$f" ] || continue
      salva_della_persona "$f" || return 1
      # Un file che la persona ha cancellato resta cancellato, anche se il rilascio lo cambia: è una sua
      # scelta, come un comando che non usa. Se serviva alla config, controlla la ferma più sotto.
      if git cat-file -e "$REF:$f" 2>/dev/null && git cat-file -e "$PRIMA:$f" 2>/dev/null; then
        git -C "$COPIA" checkout "$REF" -- "$f" >/dev/null 2>&1 || return 1
      else
        git -C "$COPIA" rm -q --force -- "$f" >/dev/null 2>&1 || return 1
      fi
    done <<< "$lista"
    # Con l'unione di settings.json (UNISCI, sotto): un rebase che riparte senza il driver tornerebbe al
    # conflitto riga per riga sul commit dopo.
    if [ "$MODO" = merge ]; then
      git ${UNISCI[@]+"${UNISCI[@]}"} -C "$COPIA" commit -q --no-edit >/dev/null 2>&1 || return 1
    else
      git ${UNISCI[@]+"${UNISCI[@]}"} -C "$COPIA" rebase --continue >/dev/null 2>&1 || in_corso || return 1
    fi
  done
}

porta_nella_orsa() {  # dopo un'applicazione riuscita: i file della persona in ~/.claude/personale/conflitti
  [ -n "$CONFLITTI_ORSA" ] && [ -d "${LAVORO:-}/conflitti" ] || return 0
  local dest="$RADICE/personale/conflitti/$(date +%Y-%m-%d_%H-%M)"
  mkdir -p "$dest" && cp -R "$LAVORO/conflitti/." "$dest/" && printf '%s\n' "$REF" > "$dest/VERSIONE.txt"
}

# Un file non salvato della persona con lo stesso nome di un file nuovo del rilascio (una skill sua, skills/nuova)
# fermava `git reset --keep` a ogni chiusura, con un motivo che non lo nominava (finding 21 del 7/11/2026). In un
# aggiornamento di Arturo il suo file va in personale/conflitti, come un conflitto; nel sync si nomina e si ferma.
# Vale anche per concludi (#5099, 10/11/2026): senza questo passo il reset falliva e la copia risolta a mano
# si cancellava.
trova_omonimi() {  # imposta OMONIMI: i file nuovi della copia ($PRIMA..HEAD) che in ~/.claude ci sono, non tracciati
  local f
  OMONIMI=""
  while IFS= read -r f; do
    [ -n "$f" ] && [ -e "$RADICE/$f" ] && ! git ls-files --error-unmatch -- "$f" >/dev/null 2>&1 && OMONIMI+="$f"$'\n'
  done < <(git -C "$COPIA" diff --name-only --diff-filter=A "$PRIMA" HEAD 2>/dev/null)
  OMONIMI=${OMONIMI%$'\n'}
}

metti_da_parte_omonimi() {  # $OMONIMI in $LAVORO/conflitti (copia) e $LAVORO/omonimi (l'originale). Esce 1 se non riesce
  local f
  [ -n "$OMONIMI" ] || return 0
  while IFS= read -r f; do
    mkdir -p "$LAVORO/conflitti/$(dirname "$f")" "$LAVORO/omonimi/$(dirname "$f")" \
      && cp -p "$RADICE/$f" "$LAVORO/conflitti/$f" && mv "$RADICE/$f" "$LAVORO/omonimi/$f" \
      && { grep -qxF -- "$f" "$LAVORO/conflitti/FILE.txt" 2>/dev/null || printf '%s\n' "$f" >> "$LAVORO/conflitti/FILE.txt"; } || {
        echo "APPLICAZIONE NON PARTITA: non riesco a mettere da parte $f, che ha lo stesso nome di un file nuovo in arrivo. ~/.claude non è stata toccata."
        rimetti_omonimi; return 1; }
  done <<< "$OMONIMI"
  CONFLITTI_ORSA=$(cat "$LAVORO/conflitti/FILE.txt")
}

rimetti_omonimi() {  # i file della persona messi da parte per gli omonimi, se l'applicazione non è entrata
  [ -d "${LAVORO:-}/omonimi" ] || return 0
  (cd "$LAVORO/omonimi" && find . -type f) | while IFS= read -r f; do
    f=${f#./}
    [ -e "$RADICE/$f" ] || { mkdir -p "$RADICE/$(dirname "$f")" && mv "$LAVORO/omonimi/$f" "$RADICE/$f"; }
  done
}

rimetti() {  # $1 = il commit messo da questa operazione, $2 = quello di prima. Torna indietro solo dal proprio commit:
  # se HEAD è un altro, un'altra sessione ha salvato intanto, e il ritorno le toglieva il commit dal ramo (#8042).
  [ "$(git rev-parse HEAD)" = "$1" ] || return 1
  git reset -q --keep "$2" 2>/dev/null || git reset -q --merge "$2" 2>/dev/null
}

porta_dentro() {  # $1 = il commit della copia, $2 = HEAD di ~/.claude quando è nata, $3 = il modo
  local nuovo=$1 prima=$2 modo=$3
  if [ "$(git rev-parse HEAD)" != "$prima" ]; then
    echo "APPLICAZIONE ANNULLATA: la tua copia è cambiata dopo la prova (un commit nuovo). Rilancia il Passo 3."
    return 1
  fi
  if [ "$nuovo" = "$prima" ]; then
    echo "GIÀ AGGIORNATO: niente da applicare"
    return 0
  fi
  if ! git reset -q --keep "$nuovo"; then
    # Un reset --keep che si rifiuta non cambia niente. Se HEAD è ancora quello di prima, la copia è com'era:
    # i file con modifiche nuove sono di un'altra sessione, arrivate dopo il controllo iniziale. Fino al 22/11/2026
    # quelle modifiche facevano cadere "pulita", e il messaggio diceva RIPRISTINO NON RIUSCITO su una config
    # intatta (revisione del 20/11, bug 13).
    if [ "$(git rev-parse HEAD)" = "$prima" ]; then
      echo "APPLICAZIONE ANNULLATA: git non ha potuto sostituire i file (vedi sopra). La copia è com'era prima"
      if ! pulita; then
        echo "Questi file hanno modifiche non salvate arrivate durante l'applicazione: salvale con /fine e rilancia."
        modificati | sed 's/^/  /'
      fi
      return 1
    fi
  fi
  # Un commit che un'altra sessione ha fatto subito dopo la sostituzione sta sopra $nuovo: l'aggiornamento è entrato.
  if git merge-base --is-ancestor "$nuovo" HEAD 2>/dev/null && pulita && controlla "$RADICE"; then
    if [ "$modo" != sync ]; then  # /aggiorna indietro torna solo sugli aggiornamenti di Arturo
      mkdir -p session-env
      printf '%s %s %s\n' "$prima" "$nuovo" "$(date +%Y-%m-%d_%H-%M)" >> session-env/aggiornamenti
      printf '%s\n' "$prima" > session-env/ultimo-aggiornamento
      rm -f session-env/aggiornamento-tolto
    fi
    segna_esito applicato "$modo"
    riporta_personale || echo "ATTENZIONE: non riesco a copiare personale/ dalla copia di prova ($COPIA): copiali a mano prima di scartarla."
    if [ -n "$CONFLITTI_ORSA" ]; then
      # Senza la copia nell'Orsa la cartella di lavoro resta: per un omonimo tiene l'unica copia del suo file.
      if porta_nella_orsa; then
        echo "Le tue versioni di questi file, andati in conflitto, sono in personale/conflitti:"
      else
        TIENI_LAVORO=1
        echo "ATTENZIONE: non riesco a copiare le tue versioni dei file in conflitto in personale/conflitti."
        echo "Restano in $LAVORO/conflitti: copiale a mano prima di cancellare quella cartella. Sono questi file:"
      fi
      segna_conflitti "$modo" "$CONFLITTI_ORSA"
      printf '%s\n' "$CONFLITTI_ORSA" | sed 's/^/  /'
    fi
    echo "APPLICATO: config integra"
    return 0
  fi
  # Non dovrebbe succedere: la copia era integra. Si torna a prima e lo si controlla.
  rimetti "$nuovo" "$prima"
  segna_esito fallito "$modo"
  if [ "$(git rev-parse HEAD)" = "$prima" ] && pulita && controlla "$RADICE"; then
    echo "APPLICAZIONE ANNULLATA: dopo l'applicazione la config risultava rotta. La copia è tornata esattamente a prima"
    return 1
  fi
  echo "RIPRISTINO NON RIUSCITO: la config risultava rotta, e la copia NON è tornata a prima. Ecco com'è adesso:"
  git status --short
  return 2
}

if [ "$MODO" = scarta ]; then
  leggi_stato || { echo "NIENTE DA SCARTARE: nessuna copia di prova in attesa"; exit 0; }
  COPIA=$S_COPIA
  togli_copia "$COPIA"; rm -f "$STATO"
  segna_esito scartato
  echo "SCARTATA: la copia di prova $COPIA non c'è più. ~/.claude non è stata toccata."
  exit 0
fi

# /aggiorna indietro (15/10/2026): torna alla versione prima dell'ultimo aggiornamento registrato e
# rifà sopra i commit della persona arrivati dopo. Il cherry-pick gira nella copia di prova, come il
# merge: un conflitto non lascia mai marcatori nei file che Claude Code sta leggendo.
if [ "$MODO" = indietro ]; then
  RIGA=$(tail -1 session-env/aggiornamenti 2>/dev/null)
  [ -n "$RIGA" ] || { echo "NIENTE DA ANNULLARE: nessun aggiornamento registrato"; exit 0; }
  read -r VPRIMA VDOPO _ <<< "$RIGA"
  pulita || { echo "RITORNO ANNULLATO: ~/.claude ha modifiche non salvate. Non ho toccato niente."; exit 1; }
  [ -f "$STATO" ] && { echo "RITORNO ANNULLATO: una copia di prova con un conflitto aspetta. Concludila o scartala prima. Non ho toccato niente."; exit 1; }
  ADESSO=$(git rev-parse HEAD)
  git merge-base --is-ancestor "$VDOPO" "$ADESSO" 2>/dev/null || {
    echo "RITORNO ANNULLATO: la versione installata non discende più dall'aggiornamento registrato. Non ho toccato niente."; exit 1; }
  nuova_copia "$VPRIMA" || { echo "RITORNO ANNULLATO: non riesco a preparare la copia di prova. Non ho toccato niente."; exit 1; }
  if [ "$VDOPO" != "$ADESSO" ] && ! git -C "$COPIA" cherry-pick "$VDOPO..$ADESSO" > "$LAVORO/esito" 2>&1; then
    togli_copia "$COPIA"
    echo "RITORNO ANNULLATO: i tuoi commit successivi non si applicano sulla versione vecchia. ~/.claude non è stata toccata."
    exit 1
  fi
  if ! controlla "$COPIA"; then
    togli_copia "$COPIA"
    echo "RITORNO ANNULLATO: la versione di prima avrebbe lasciato la config rotta. ~/.claude non è stata toccata."
    exit 1
  fi
  NUOVO=$(git -C "$COPIA" rev-parse HEAD)
  togli_copia "$COPIA"
  if [ "$(git rev-parse HEAD)" != "$ADESSO" ]; then
    echo "RITORNO ANNULLATO: mentre preparavo il ritorno un'altra sessione ha salvato un commit. Non ho toccato niente: rilancia /aggiorna indietro."
    exit 1
  fi
  if git reset -q --keep "$NUOVO" && pulita && controlla "$RADICE"; then
    sed -i.bak '$d' session-env/aggiornamenti && rm -f session-env/aggiornamenti.bak
    # Il rilascio tolto non torna da solo alla chiusura dopo (7/11/2026): bin/aggiornamenti.py lo lascia a
    # /aggiorna. Un rilascio più nuovo si installa come sempre.
    TOLTO=$(git describe --tags --abbrev=0 --match 'v[0-9]*' "$VDOPO" 2>/dev/null)
    [ -n "$TOLTO" ] && git rev-list -n 1 "$TOLTO" > session-env/aggiornamento-tolto 2>/dev/null
    segna_esito indietro
    echo "TORNATO INDIETRO: config integra"
    exit 0
  fi
  if [ "$(git rev-parse HEAD)" = "$ADESSO" ] && pulita && controlla "$RADICE"; then
    echo "RITORNO ANNULLATO: git non ha potuto sostituire i file (vedi sopra). ~/.claude è com'era prima"
    exit 1
  fi
  rimetti "$NUOVO" "$ADESSO"
  if [ "$(git rev-parse HEAD)" = "$ADESSO" ] && pulita && controlla "$RADICE"; then
    echo "RITORNO ANNULLATO: dopo il ritorno la config risultava rotta. ~/.claude è tornata com'era prima"
    exit 1
  fi
  echo "RIPRISTINO NON RIUSCITO: ~/.claude NON è tornata a prima. Ecco com'è adesso:"
  git status --short
  exit 2
fi

if [ "$MODO" = concludi ]; then
  leggi_stato || { echo "APPLICAZIONE NON PARTITA: nessuna copia di prova in attesa"; exit 1; }
  COPIA=$S_COPIA PRIMA=$S_PRIMA DA_DOVE=$S_MODO
  if [ ! -d "$COPIA" ]; then
    rm -f "$STATO"
    echo "APPLICAZIONE NON PARTITA: la copia di prova non c'è più. Rilancia il Passo 3."
    exit 1
  fi
  if ! controlla "$COPIA"; then
    echo "APPLICAZIONE NON PARTITA: nella copia di prova restano conflitti. ~/.claude non è stata toccata:"
    mostra_problemi "$COPIA"
    exit 1
  fi
  pulita || { echo "APPLICAZIONE NON PARTITA: ~/.claude ha modifiche non salvate. Non ho toccato niente."; exit 1; }
  # I file già risolti col rilascio prima del conflitto rimasto alla persona hanno la sua versione in
  # <copia>/../conflitti: concludi la porta nell'Orsa come un'applicazione senza conflitti (7/11/2026).
  LAVORO=$(dirname "$COPIA")
  if [ -s "$LAVORO/conflitti/FILE.txt" ]; then
    CONFLITTI_ORSA=$(cat "$LAVORO/conflitti/FILE.txt")
  fi
  trova_omonimi
  if [ -n "$OMONIMI" ]; then
    orsa_viaggia "${DA_DOVE:-merge}"
    if [ "$ORSA_VIAGGIA" = 0 ]; then
      echo "APPLICAZIONE NON PARTITA: questi file tuoi, non salvati con un commit, hanno lo stesso nome di file nuovi in arrivo:"
      printf '%s\n' "$OMONIMI" | sed 's/^/  /'
      echo "Rinominali o salvali con un commit, poi rilancia concludi. La copia di prova risolta resta: $COPIA"
      exit 1
    fi
    metti_da_parte_omonimi || exit 1
  fi
  [ -z "$CONFLITTI_ORSA" ] || [ -n "$REF" ] || REF=$(git -C "$COPIA" describe --tags --abbrev=0 2>/dev/null)
  porta_dentro "$(git -C "$COPIA" rev-parse HEAD)" "$PRIMA" "${DA_DOVE:-merge}"; esito=$?
  # La copia di prova si toglie solo dopo un'applicazione entrata: contiene il lavoro di chi ha risolto il
  # conflitto, e prima un reset fallito la cancellava insieme a quel lavoro (#5099, 10/11/2026).
  if [ $esito != 0 ]; then
    rimetti_omonimi
    echo "La copia di prova risolta resta: $COPIA"
    exit $esito
  fi
  togli_copia "$COPIA"; rm -f "$STATO"
  exit 0
fi

case "$MODO" in merge|rebase|sync) ;; *) echo "APPLICAZIONE NON PARTITA: modo sconosciuto \"$MODO\""; exit 1 ;; esac
[ -n "$REF" ] || { echo "APPLICAZIONE NON PARTITA: manca la versione da applicare"; exit 1; }

MODIFICATI=$(modificati)
if [ -n "$MODIFICATI" ]; then
  echo "APPLICAZIONE NON PARTITA: questi file hanno modifiche tue non ancora salvate con un commit:"
  printf '%s\n' "$MODIFICATI" | sed 's/^/  /'
  echo "Non ho toccato niente."
  exit 1
fi
if ! controlla "$RADICE"; then
  echo "APPLICAZIONE NON PARTITA: la config è già rotta prima dell'aggiornamento. Non ho toccato niente:"
  python3 hooks/controlla-config.py "$RADICE" 2>/dev/null | sed 's/^/  /'
  exit 1
fi

# Una copia di prova con un conflitto aspetta: può contenere il lavoro di chi la stava risolvendo.
# Nessun modo la sostituisce in silenzio: si conclude, o si scarta col sì della persona. Una copia
# sparita (cancellata a mano, o nella cartella temporanea delle versioni prima del 15/10) non ha
# niente da perdere: si toglie il registro.
if leggi_stato; then
  VECCHIA=$S_COPIA VECCHIO_MODO=$S_MODO NATA=$S_NATA
  if [ ! -d "$VECCHIA" ]; then
    togli_copia "$VECCHIA"; rm -f "$STATO"
    echo "Una copia di prova in attesa non c'era più: tolta dal registro."
  elif [ -z "$(git -C "$VECCHIA" diff --name-only --diff-filter=U 2>/dev/null)" ] && ! (COPIA=$VECCHIA; in_corso) \
      && [ "$(git -C "$VECCHIA" rev-parse HEAD 2>/dev/null)" != "${S_PRIMA:-}" ]; then
    # Conflitti risolti e rebase o merge conclusi: la copia aspetta solo il sì della persona (concludi). La
    # patch qui sotto la salvava vuota, perché la risoluzione sta nei commit, e il lavoro andava rifatto
    # (finding 16 del 7/11/2026). Non si tocca.
    echo "APPLICAZIONE NON PARTITA: una copia di prova risolta aspetta il tuo sì${NATA:+ dal ${NATA/_/ alle }}: $VECCHIA"
    echo "Portala dentro con /aggiorna (\"Risolvere un conflitto\", concludi) oppure scartala. ~/.claude non è stata toccata."
    exit 1
  elif [ "$VECCHIO_MODO" != sync ] && [ "$ORSA_VIAGGIA" = 1 ] \
      && ! da_risolvere_a_mano "$(git -C "$VECCHIA" diff --name-only --diff-filter=U 2>/dev/null)"; then
    # Una copia in attesa da un aggiornamento di Arturo fermava ogni aggiornamento dopo (3/11/2026). Il suo
    # stato, col lavoro di chi la stava risolvendo, va in una patch nell'Orsa; poi la copia si toglie e
    # l'aggiornamento riparte, con i conflitti risolti come sopra.
    SALVA="$RADICE/personale/conflitti/$(date +%Y-%m-%d_%H-%M)"
    RIF="refs/arturo/copie-in-attesa/$(date +%Y%m%d-%H%M%S)"
    if mkdir -p "$SALVA" && salva_in_attesa "$VECCHIA" "$RIF" "$SALVA/copia-in-attesa.patch"; then
      togli_copia "$VECCHIA"; rm -f "$STATO"
      echo "Una copia di prova con un conflitto aspettava${NATA:+ dal ${NATA/_/ alle }}: il suo stato è in $SALVA/copia-in-attesa.patch, tutti i suoi file in $RIF, e l'aggiornamento riparte."
    else
      echo "APPLICAZIONE NON PARTITA: una copia di prova con un conflitto aspetta, e non riesco a salvarla in personale/conflitti: $VECCHIA. ~/.claude non è stata toccata."
      exit 1
    fi
  else
    case "$VECCHIO_MODO" in sync) DA="dal sync fra le tue macchine" ;; *) DA="da un aggiornamento di Arturo" ;; esac
    echo "APPLICAZIONE NON PARTITA: una copia di prova con un conflitto aspetta${NATA:+ dal ${NATA/_/ alle }}, $DA: $VECCHIA"
    echo "Concludila (/aggiorna, \"Risolvere un conflitto\") oppure scartala con: aggiorna-applica.sh <radice> scarta. ~/.claude non è stata toccata."
    exit 1
  fi
fi

PRIMA=$(git rev-parse HEAD)
if ! nuova_copia "$PRIMA"; then
  echo "APPLICAZIONE NON PARTITA: non riesco a preparare la copia di prova. Non ho toccato niente."
  exit 1
fi

if [ "$MODO" != sync ] && ! separa_nella_copia; then
  togli_copia "$COPIA"
  echo "APPLICAZIONE NON PARTITA: spostando le tue modifiche ai comandi in personale/ qualcosa non è andato. ~/.claude non è stata toccata."
  exit 1
fi

# settings.json si unisce come JSON (22/10/2026): il 21/10 un hook aggiunto da Arturo e righe vicine
# cambiate dalla persona, o da un'app come iTerm2, hanno fermato l'aggiornamento di tutti. L'unione
# viene dalla versione in arrivo e vale solo qui, per questo comando. Se la versione non ce l'ha, o se
# le due parti hanno cambiato la stessa cosa, resta il conflitto riga per riga di sempre.
UNISCI=()
if git show "$REF:bin/unisci-settings.py" > "$LAVORO/unisci-settings.py" 2>/dev/null; then
  printf 'settings.json merge=arturo-settings\n' > "$LAVORO/attributi"
  UNISCI=(-c "core.attributesFile=$LAVORO/attributi"
          -c "merge.arturo-settings.driver=python3 \"$LAVORO/unisci-settings.py\" %O %A %B")
fi
if [ "$MODO" = merge ]; then
  git ${UNISCI[@]+"${UNISCI[@]}"} -C "$COPIA" merge --no-edit "$REF" > "$LAVORO/esito" 2>&1
elif [ "$MODO" = sync ]; then
  # Nel sync fra macchine un aggiornamento di Arturo appena unito con merge può non essere ancora
  # pushato: un rebase semplice lo appiattiva in commit singoli e la storia di upstream si perdeva
  # (30/10/2026, migrazione della config di chi mantiene Arturo). --rebase-merges rifà il merge.
  git ${UNISCI[@]+"${UNISCI[@]}"} -C "$COPIA" rebase --rebase-merges "$REF" > "$LAVORO/esito" 2>&1
else
  git ${UNISCI[@]+"${UNISCI[@]}"} -C "$COPIA" rebase "$REF" > "$LAVORO/esito" 2>&1
fi
rc=$?
# Un comando che esce con 0 può lasciare file in conflitto: conta lo stato, non il codice d'uscita.
CONFLITTI=$(git -C "$COPIA" diff --name-only --diff-filter=U)
if [ -n "$CONFLITTI" ] && risolvi_nella_orsa; then
  CONFLITTI_ORSA=$(cat "$LAVORO/conflitti/FILE.txt" 2>/dev/null)
  CONFLITTI=""; rc=0
elif [ -n "$CONFLITTI" ]; then
  # Resta un conflitto che non si risolve da solo (settings.json, un CLAUDE.md): la copia aspetta /aggiorna,
  # con i file già risolti col rilascio e le versioni della persona in $LAVORO/conflitti.
  CONFLITTI=$(git -C "$COPIA" diff --name-only --diff-filter=U)
  [ -n "$CONFLITTI" ] || CONFLITTI=$(cat "$LAVORO/conflitti/FILE.txt" 2>/dev/null)
fi
if [ $rc != 0 ] || [ -n "$CONFLITTI" ]; then
  if [ -n "$CONFLITTI" ]; then
    printf '%s %s %s %s\n' "$COPIA" "$PRIMA" "$MODO" "$(date +%Y-%m-%d_%H:%M)" > "$STATO"
    segna_esito conflitto "$MODO"
    segna_conflitti "$MODO" "$CONFLITTI"
    echo "APPLICAZIONE ANNULLATA: CONFLITTO. La tua copia è com'era prima, e nei suoi file non c'è nessun marcatore."
    echo "Copia di prova con i conflitti: $COPIA"
    echo "File in conflitto:"
    printf '%s\n' "$CONFLITTI" | sed 's/^/  /'
    exit 1
  fi
  tail -5 "$LAVORO/esito"
  # Il motivo sta nella riga d'esito: l'avvio mostra solo quella, e "vedi sopra" lì non aveva un sopra (#7749). Senza le
  # parentesi di git, che possono portare il nome della persona e del computer.
  MOTIVO=$(grep -E '^(fatal|errore?):' "$LAVORO/esito" | tail -1 | sed 's/ (.*//' | cut -c1-120)
  togli_copia "$COPIA"
  segna_esito fallito "$MODO"
  echo "APPLICAZIONE ANNULLATA: git si è fermato${MOTIVO:+ ($MOTIVO)}. La tua copia è com'era prima"
  exit 1
fi
if ! controlla "$COPIA"; then
  mostra_problemi "$COPIA"
  togli_copia "$COPIA"
  segna_esito fallito "$MODO"
  echo "APPLICAZIONE ANNULLATA: la versione in arrivo avrebbe lasciato la config rotta. La tua copia è com'era prima"
  exit 1
fi
# I file omonimi della persona (trova_omonimi, sopra): nel sync si nominano e ci si ferma.
trova_omonimi
if [ -n "$OMONIMI" ] && [ "$ORSA_VIAGGIA" = 0 ]; then
  togli_copia "$COPIA"
  echo "APPLICAZIONE NON PARTITA: questi file tuoi, non salvati con un commit, hanno lo stesso nome di file nuovi in arrivo:"
  printf '%s\n' "$OMONIMI" | sed 's/^/  /'
  echo "Rinominali o salvali con un commit, poi rilancia. Non ho toccato niente."
  exit 1
fi
metti_da_parte_omonimi || { togli_copia "$COPIA"; exit 1; }
porta_dentro "$(git -C "$COPIA" rev-parse HEAD)" "$PRIMA" "$MODO"; esito=$?
[ $esito = 0 ] || rimetti_omonimi
togli_copia "$COPIA"
exit $esito
