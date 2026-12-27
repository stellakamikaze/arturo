#!/bin/bash
# Hook Avvio Sessione - Caricamento Memoria
# Carica il contesto del progetto all'avvio della sessione

# Claude Code legge l'uscita dell'hook in UTF-8. Su Windows python3 scrive in cp1252 quando lo stdout è
# una pipe: la riga DERIVA arrivava con "pu\xf2" al posto di "può" (5/11/2026, #4790).
export PYTHONIOENCODING=utf-8
# La config in uso: CLAUDE_CONFIG_DIR se c'è, come radice_orsa() di hooks/radici.py. Con una seconda config
# l'avvio scriveva ancora in ~/.claude (revisione del 4/12/2026, rilievo n. 35, PP08 di tests/test_profilo_pulito.py).
ORSA_RADICE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
# Su Windows bash riscrive HOME come /c/..., ma CLAUDE_CONFIG_DIR arriva com'è, con le barre rovesciate: awk -v
# leggeva "\U" e "\A" del percorso come sequenze e non trovava novita-viste (AV06 e AV07 sul gate del 6/12/2026).
ORSA_RADICE="${ORSA_RADICE//\\//}"
# Il nome della config negli avvisi: ~/.claude per quella di sempre, altrimenti il percorso vero. Con
# CLAUDE_CONFIG_DIR gli avvisi CONFIG dicevano ~/.claude, che non è la config in uso (revisione del 4/12/2026).
if [ "$ORSA_RADICE" = "$HOME/.claude" ]; then ORSA_MOSTRA="~/.claude"; else ORSA_MOSTRA="$ORSA_RADICE"; fi

# Tetto di tempo (#6370, 22/11/2026). Claude Code annulla questo hook dopo 10 secondi e, quando lo annulla,
# butta tutto quello che ha stampato e chiude i processi figli. Su un Windows succedeva in 10 avvii su 11 dal
# 20/11: lo stesso hook dura 4 secondi a macchina ferma e 11 sotto carico. Allora il lavoro lo fa una seconda
# copia di questo file (ARTURO_AVVIO_CORPO=1), e questa ne passa le righe man mano. A 7,5 secondi smette di
# aspettare, dice che mancano avvisi ed esce: le righe già uscite restano. Quelle che arrivano dopo le raccoglie
# un lettore staccato in session-env/avvio-resto-<sessione>, e hub.py le dà al primo messaggio o comando (#7469,
# 11/12/2026: su un Windows 53 avvii su 95 in una settimana perdevano gli ultimi avvisi). Lo stdin, il JSON di Claude Code, lo eredita lei;
# il suo stderr va in session-env/avvio-errori.log, perché un figlio che tiene aperto lo stderr dell'hook
# farebbe aspettare Claude Code fino al timeout. ARTURO_AVVIO_TETTO_MS cambia il tetto (i banchi), 0 lo spegne.
if [ -z "${ARTURO_AVVIO_CORPO:-}" ] && [ "${ARTURO_AVVIO_TETTO_MS:-7500}" != 0 ]; then
  _tetto_ms=${ARTURO_AVVIO_TETTO_MS:-7500}
  case "$_tetto_ms" in (*[!0-9]*|"") _tetto_ms=7500 ;; esac
  _inizio_us=${EPOCHREALTIME//[.,]/}
  mkdir -p "$ORSA_RADICE/session-env" 2>/dev/null
  # exec: bash 3.2 (macOS) non sostituisce la subshell col comando e la lascia viva con lo stderr dell'hook
  # aperto fino alla fine del lavoro, e Claude Code aspetta (#6454, 23/11/2026).
  exec 3< <(export ARTURO_AVVIO_CORPO=1; exec "$BASH" "${BASH_SOURCE[0]}" 2>"$ORSA_RADICE/session-env/avvio-errori.log")
  _tagliato=0
  _sessione=""   # la dice la copia che lavora, che legge il JSON: una riga @ARTURO-SESSIONE, mai mostrata
  while :; do
    if [ -n "$_inizio_us" ]; then
      _ora_us=${EPOCHREALTIME//[.,]/}
      _resta_ms=$(( _tetto_ms - (_ora_us - _inizio_us) / 1000 ))
      _ms="00$(( _resta_ms % 1000 ))"
      _attesa="$(( _resta_ms / 1000 )).${_ms: -3}"
    else
      # bash 3.2 (macOS): niente EPOCHREALTIME e read -t solo a secondi interi. SECONDS conta a scatti di
      # un secondo, quindi un secondo di margine.
      _resta_ms=$(( _tetto_ms - SECONDS * 1000 - 1000 ))
      _attesa=$(( _resta_ms / 1000 ))
    fi
    if [ "$_resta_ms" -le 0 ] || [ "$_attesa" = 0 ]; then _tagliato=1; _riga=""; break; fi
    _riga=""
    _prima=$SECONDS
    if IFS= read -r -t "$_attesa" _riga <&3; then
      case "$_riga" in @ARTURO-SESSIONE:*) _sessione="${_riga#*:}"; continue ;; esac
      printf '%s\n' "$_riga"
    else
      _rc=$?
      # bash 3.2 esce con 1 sia allo scadere sia a fine flusso: lì lo scadere si riconosce dal tempo passato.
      if [ "$_rc" -gt 128 ] || { [ -z "$_inizio_us" ] && [ $(( SECONDS - _prima )) -ge "$_attesa" ]; }; then
        _tagliato=1
      elif [ -n "$_riga" ]; then
        printf '%s\n' "$_riga"
      fi
      break
    fi
  done
  if [ "$_tagliato" = 1 ]; then
    # Il lettore staccato: niente stdin, stdout e stderr dell'hook, o Claude Code lo aspetterebbe. Il file prende
    # il suo nome solo quando è intero. Un minuto senza righe lo chiude.
    (
      # La lettura interrotta dal tetto può aver preso mezza riga: si unisce a quella che segue.
      _resto=""
      _inizio_riga="$_riga"
      while _riga=""; IFS= read -r -t 60 _riga <&3 || [ -n "$_riga" ]; do
        _riga="$_inizio_riga$_riga"
        _inizio_riga=""
        case "$_riga" in
          @ARTURO-SESSIONE:*) _sessione="${_riga#*:}" ;;
          *) _resto="$_resto$_riga"$'\n' ;;
        esac
      done
      [ -n "$_sessione" ] && [ -n "$_resto" ] || exit 0
      _file="$ORSA_RADICE/session-env/avvio-resto-$_sessione"
      find "$ORSA_RADICE/session-env" -maxdepth 1 -name 'avvio-resto-*' -mtime +1 -delete
      printf '%s' "$_resto" > "$_file.tmp" && mv -f "$_file.tmp" "$_file"
    ) </dev/null >/dev/null 2>&1 &
    printf '%s\n' "${_inizio_us:-$SECONDS}" >> "$ORSA_RADICE/session-env/avvio-tagli.log" 2>/dev/null
    echo "AVVIO: il computer è lento in questo momento e il controllo di avvio si è fermato a $(( _tetto_ms / 1000 )) secondi, prima del limite di Claude Code. Gli avvisi rimasti arrivano da soli con un messaggio o un comando dei prossimi."
  fi
  exit 0
fi

# Un avvio senza persona (claude -p, l'SDK: CLAUDE_CODE_ENTRYPOINT sdk-*): nessuno legge. Un avviso che esce una
# volta sola, o una volta al giorno, non si stampa e non si consuma, o l'avvio vero dopo tace (#6881, e dal 12/12/2026
# tutti: #7503). La stessa regola per gli script Python è senza_persona() in hooks/radici.py.
SENZA_PERSONA=0
case "${CLAUDE_CODE_ENTRYPOINT:-}" in sdk-*) SENZA_PERSONA=1 ;; esac

PROJECT_ROOT="${PWD}"
PROJECT_NAME="${PROJECT_ROOT%/}"
PROJECT_NAME="${PROJECT_NAME##*/}"   # lo legge personale/session-start.sh, eseguito in fondo
[ -n "$PROJECT_NAME" ] || PROJECT_NAME="/"

# Meno processi all'avvio (#7256, 6/12/2026): su Windows ogni processo, anche una subshell $(...), costa
# 30-70 ms. Un file di una riga si legge con read, una cartella fisica con cd -P: nessun processo.
# leggi VAR FILE: la prima riga di FILE in VAR, vuota se il file manca.
leggi() {
  local _r=""
  [ -r "$2" ] && { IFS= read -r _r < "$2" || true; } 2>/dev/null
  _r="${_r%$'\r'}"
  printf -v "$1" '%s' "$_r"
}
# leggi_tutto VAR FILE: il file intero in VAR, vuoto se manca.
leggi_tutto() {
  local _r=""
  [ -r "$2" ] && { IFS= read -r -d '' _r < "$2" || true; } 2>/dev/null
  printf -v "$1" '%s' "$_r"
}
# fisica VAR CARTELLA: la cartella senza link simbolici (come pwd -P), vuota se non esiste.
fisica() {
  local _ora="$PWD" _v=""
  CDPATH= cd -P "$2" >/dev/null 2>&1 && _v="$PWD" && CDPATH= cd "$_ora" >/dev/null 2>&1
  printf -v "$1" '%s' "$_v"
}

# Il titolo della scheda lo scrive scheda-terminale.py a ogni evento, anche nel Terminale di macOS
# (dal 19/10/2026). Il titolo della finestra via osascript è uscito il 20/10: lo sovrascriveva già il
# primo evento, e osascript poteva far chiedere a macOS il permesso di Automazione (#3587).
[ -d "$ORSA_RADICE/session-env" ] || mkdir -p "$ORSA_RADICE/session-env"   # dir gitignored: non esiste su un clone fresco

# Il comando arturo per nome anche nei comandi di Claude (segnalazione n. 33, 29/10/2026): Claude Code
# applica ai comandi Bash della sessione le righe export che un hook di avvio scrive in $CLAUDE_ENV_FILE.
# Una riga sola per file: /clear e la ripresa rilanciano l'avvio.
# ARTURO_CODICE dice dove sta il codice di Arturo: ~/.claude oggi, la cartella del plugin domani
# (docs/strati.md). I comandi scrivono ${ARTURO_CODICE:-$HOME/.claude}/bin/..., mai ~/.claude/bin/...
# Su Windows il percorso dell'hook arriva con le barre rovesciate (C:\...\hooks\session-start.sh): senza `\\` nel
# case l'avvio prendeva la cartella sopra quella del progetto come codice di Arturo (gate rilascio del 6/12/2026).
case "${BASH_SOURCE[0]}" in */*|*\\*) _qui="${BASH_SOURCE[0]%[/\\]*}" ;; *) _qui=. ;; esac
ARTURO_CODICE=""
CDPATH= cd "${_qui:-/}/.." >/dev/null 2>&1 && ARTURO_CODICE="$PWD" && CDPATH= cd "$PROJECT_ROOT" >/dev/null 2>&1
[ -n "$ARTURO_CODICE" ] || ARTURO_CODICE="$ORSA_RADICE"
# I passi Python dell'avvio girano in un solo processo (hooks/avvio_passi.py, 5/12/2026): `passo` li mette in coda,
# `passi_esegui` li lancia e svuota la coda. Su Windows ogni python3 costava 0,07-0,3 s solo per partire, e l'avvio
# superava il tetto di 7,5 s in più di metà delle sessioni su un PC Windows. Opzioni di un passo: hooks/avvio_passi.py.
PASSI=()
passo() { PASSI+=(--passo "$@"); }
passi_esegui() {
  local rc=0
  [ "${#PASSI[@]}" -gt 0 ] || return 0
  if [ -f "$ARTURO_CODICE/hooks/avvio_passi.py" ]; then
    printf '%s' "${1:-}" | python3 "$ARTURO_CODICE/hooks/avvio_passi.py" "${PASSI[@]}" 2>/dev/null || rc=$?
  else
    rc=1
  fi
  PASSI=()
  return $rc
}
# Il git di ~/.claude si chiede una volta: prima lo chiedevano cinque blocchi, un processo git ciascuno.
# Un solo git anche per i percorsi che servono dopo: rebase a metà e copia di prova in attesa (#7256).
# I percorsi relativi sono relativi a ~/.claude.
# Solo se il repository è proprio ~/.claude: rev-parse risale le cartelle, e con i dotfiles in un repository sulla HOME
# l'avvio faceva il fetch di quello e gliene attribuiva lo stato (12/12/2026, #7503).
CONFIG_GIT=0
CONFIG_GIT_DIR="" CONFIG_REBASE_MERGE="" CONFIG_REBASE_APPLY="" ATTESA=""
if [ -e "$ORSA_RADICE/.git" ] && _righe=$(git -C "$ORSA_RADICE" rev-parse --git-dir --git-path rebase-merge --git-path rebase-apply \
    --git-path arturo-aggiorna-copia 2>/dev/null); then
  CONFIG_GIT=1
  { IFS= read -r CONFIG_GIT_DIR; IFS= read -r CONFIG_REBASE_MERGE; IFS= read -r CONFIG_REBASE_APPLY
    IFS= read -r ATTESA; } <<< "$_righe"
  for _v in CONFIG_GIT_DIR CONFIG_REBASE_MERGE CONFIG_REBASE_APPLY ATTESA; do
    case "${!_v}" in /*|?:*|"") ;; *) printf -v "$_v" '%s' "$ORSA_RADICE/${!_v}" ;; esac
  done
fi
# Il file dei comandi della sessione si legge una volta: prima tre grep, uno per riga da aggiungere.
CLAUDE_ENV_TESTO=""
[ -n "${CLAUDE_ENV_FILE:-}" ] && leggi_tutto CLAUDE_ENV_TESTO "$CLAUDE_ENV_FILE"
if [ -n "${CLAUDE_ENV_FILE:-}" ] && [ -n "$ARTURO_CODICE" ] && [[ "$CLAUDE_ENV_TESTO" != *arturo-bin-nel-path* ]]; then
  printf 'export ARTURO_CODICE="%s"; export PATH="%s/bin:$PATH"  # arturo-bin-nel-path\n' \
    "$ARTURO_CODICE" "$ARTURO_CODICE" >> "$CLAUDE_ENV_FILE" 2>/dev/null || true
fi
# Le shell in background di una sessione chiusa restano accese: Claude Code non le spegne (24/11/2026, 23 su
# un Mac in 11 giorni). bin/shell-orfane.py chiude quelle senza più una sessione di Claude per padre, e scrive
# cosa ha chiuso in data/logs/shell-orfane.log. Staccata e muta: l'avvio non la aspetta. Su Windows non fa niente.
[ -f "$ARTURO_CODICE/bin/shell-orfane.py" ] && ( python3 "$ARTURO_CODICE/bin/shell-orfane.py" chiudi </dev/null >/dev/null 2>&1 & )
# Una sessione aperta dal demone di `claude --bg` eredita il PATH minimo di launchd
# (/usr/bin:/bin:/usr/sbin:/sbin), senza Homebrew: node, npm e gh sembrano mancare anche se ci sono
# (15/11/2026). Le cartelle che esistono e mancano dal PATH entrano in coda, dopo quelle di sistema,
# per l'avviso su node qui sotto e per i comandi di Claude. ARTURO_PATH_CANDIDATE vuota le spegne (banchi).
AGGIUNTE_PATH=""
_vecchio_ifs="$IFS"; IFS=:
for _d in ${ARTURO_PATH_CANDIDATE-/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.local/node/bin}; do
  [ -n "$_d" ] && [ -d "$_d" ] || continue
  case ":$PATH:" in *":$_d:"*) ;; *) AGGIUNTE_PATH="${AGGIUNTE_PATH:+$AGGIUNTE_PATH:}$_d" ;; esac
done
IFS="$_vecchio_ifs"
if [ -n "$AGGIUNTE_PATH" ]; then
  PATH="$PATH:$AGGIUNTE_PATH"
  if [ -n "${CLAUDE_ENV_FILE:-}" ] && [[ "$CLAUDE_ENV_TESTO" != *arturo-path-completo* ]]; then
    printf 'export PATH="$PATH:%s"  # arturo-path-completo\n' "$AGGIUNTE_PATH" >> "$CLAUDE_ENV_FILE" 2>/dev/null || true
  fi
fi
# zsh come bash nei comandi di Claude (segnalazione n. 46, 3/11/2026): un glob senza file, una parola
# che inizia con = e una variabile non quotata fanno come in bash. Prima lo faceva il mod riscrivi-bash
# mettendo `setopt` davanti al comando, e in modalità auto Claude Code respinge un comando cambiato dopo
# la revisione: andava rilanciato identico. Il mod è uscito il 3/11/2026; bash-dispatcher.sh legge il
# marcatore e non blocca più un glob in un'opzione.
# `if ... fi` esce 0 anche in bash, dove la riga non fa niente.
if [ -n "${CLAUDE_ENV_FILE:-}" ] && [[ "$CLAUDE_ENV_TESTO" != *arturo-zsh-come-bash* ]]; then
  printf '%s\n' 'if [ -n "${ZSH_VERSION:-}" ]; then setopt nonomatch noequals shwordsplit; fi  # arturo-zsh-come-bash' \
    >> "$CLAUDE_ENV_FILE" 2>/dev/null || true
fi
# Col plugin il codice sta in una cartella che cambia a ogni versione. La barra in basso la legge da
# ~/.claude/arturo/radice, e il modello la riceve qui: Read non espande $ARTURO_CODICE (docs/prove-plugin.md).
# Il puntatore sta dove lo leggono la barra e il lanciatore di scrape: ORSA_RADICE, definita in testa (lotto L10).
# Una sessione aperta prima di un aggiornamento gira ancora dalla cartella della versione vecchia, e a
# ogni /clear riportava radice indietro (27/11/2026: 0.2.26 installata, radice di nuovo a 0.2.25). radice_si_scrive dice no solo se la radice indicata esiste, sta nella stessa cartella dei
# plugin e ha una versione più nuova, oppure se indica un plugin installato e la sessione gira da fuori dai
# plugin (--plugin-dir). Un clone, una cartella sparita o un nome senza versione si scrivono.
# Su Windows pwd di Git Bash dà /c/... o /tmp/..., che Python, la barra e Read non aprono (gate CI Windows,
# HS05-HS09, 1/12/2026, #6455): nel puntatore va la forma di Windows di pwd -W (C:/...). Fuori da Windows
# pwd -W non esiste e resta la forma di pwd.
forma_nativa() {
  local p
  p="$(cd "$1" 2>/dev/null && { pwd -W 2>/dev/null || pwd; })"
  printf '%s' "${p:-$1}"
}
radice_si_scrive() {
  local ora="$1" nuova="$2" a b i x y
  [ -n "$ora" ] && [ -d "$ora" ] || return 0
  # Le forme dello stesso percorso su Windows (/c/..., C:/..., C:\...) si confrontano per cartella vera.
  ora="$(forma_nativa "$ora")"; nuova="$(forma_nativa "$nuova")"
  # Una sessione con --plugin-dir gira da una cartella fuori dai plugin installati (un banco come
  # tests/scelta_skill.py, un clone provato a mano). Se radice indica un plugin installato che esiste, resta lì:
  # il 9/12/2026 i banchi la riscrivevano verso una cartella temporanea, poi cancellata (#7396, HS15).
  local plugin
  plugin="$(forma_nativa "$ORSA_RADICE/plugins")"
  [[ "$ora" == "$plugin"/* && "$nuova" != "$plugin"/* ]] && return 1
  [ "$(dirname "$ora")" = "$(dirname "$nuova")" ] || return 0
  a="$(basename "$ora")"; b="$(basename "$nuova")"
  [[ "$a" =~ ^[0-9]+(\.[0-9]+)*$ && "$b" =~ ^[0-9]+(\.[0-9]+)*$ ]] || return 0
  local -a va vb
  IFS=. read -r -a va <<< "$a"
  IFS=. read -r -a vb <<< "$b"
  for ((i = 0; i < ${#va[@]} || i < ${#vb[@]}; i++)); do
    x=$((10#${va[i]:-0})); y=$((10#${vb[i]:-0}))
    [ "$x" -gt "$y" ] && return 1
    [ "$x" -lt "$y" ] && return 0
  done
  return 0
}
# Codice in una cartella diversa dalla config (il plugin): lo chiede anche l'invito a /setup più sotto.
fisica _codice_fisico "$ARTURO_CODICE"
fisica _orsa_fisica "$ORSA_RADICE"
CODICE_A_PARTE=0
[ "$_codice_fisico" != "$_orsa_fisica" ] && CODICE_A_PARTE=1
if [ "$CODICE_A_PARTE" = 1 ]; then
  leggi _radice_ora "$ORSA_RADICE/arturo/radice"
  _codice_nativo="$(forma_nativa "$ARTURO_CODICE")"
  { [ -d "$ORSA_RADICE/arturo" ] || mkdir -p "$ORSA_RADICE/arturo" 2>/dev/null; } \
    && { [ "$_radice_ora" = "$_codice_nativo" ] || ! radice_si_scrive "$_radice_ora" "$_codice_nativo" \
         || printf '%s' "$_codice_nativo" > "$ORSA_RADICE/arturo/radice" 2>/dev/null; } || true
  echo "ARTURO: il codice di Arturo sta in $_codice_nativo (\$ARTURO_CODICE nel Bash). Un percorso \$ARTURO_CODICE/... o \${CLAUDE_PLUGIN_ROOT}/... in un testo di Arturo letto con Read si legge da lì."
fi

# Info directory di lavoro e macchina: con piu' computer, Claude sa su quale lavora.
echo "DIRECTORY: $PROJECT_ROOT"
# I testi di Arturo dicono ~/.claude. Con una seconda config Claude leggeva e scriveva lì CLAUDE.md, personale/ e
# data/ dell'altra (revisione del 13/12/2026, #7523, S05).
[ "$ORSA_MOSTRA" = "~/.claude" ] || echo "CONFIG IN USO: $ORSA_MOSTRA. Dove un testo di Arturo dice ~/.claude, leggi e scrivi in questa cartella: ~/.claude è un'altra configurazione."
MACCHINA=$(scutil --get ComputerName 2>/dev/null || hostname 2>/dev/null)
[ -n "$MACCHINA" ] && echo "MACCHINA: $MACCHINA"

# Una sessione sotto .claude/worktrees/ è isolata: la regola dei comandi torna a ogni avvio e dopo un compact
# (#7254, 5/12/2026). Prima la dava solo /inizio, e si perdeva. Dopo EnterWorktree la dà hub.py post.
case "$PWD" in
  */.claude/worktrees/*) passo "$ARTURO_CODICE/hooks/regola-worktree.py" riga ;;
esac

# Il nome scelto dalla persona per Arturo (bin/nome.py, Fase F3 del piano della catena, #5711): sta
# nell'Orsa, in personale/nome.txt. Senza il file non stampa niente. Anche dopo un compact.
if [ -f "$ORSA_RADICE/personale/nome.txt" ] && [ -f "$ARTURO_CODICE/bin/nome.py" ]; then
  passo "$ARTURO_CODICE/bin/nome.py" riga
fi

# Una config che usa file di un'altra config (bin/profili.py, #7120): con due account sullo stesso computer
# i testi personali entravano nelle sessioni dell'azienda. Senza collegamenti verso un'altra config tace.
[ -f "$ARTURO_CODICE/bin/profili.py" ] && passo "$ARTURO_CODICE/bin/profili.py" riga

# La barra in basso (statusline.js) gira con node, e scrive le metriche che legge l'avviso sul contesto
# (context-monitor.py, dentro hub.py post dal 23/11/2026).
# Claude Code si installa anche senza node, e allora restano spenti in silenzio (19/10/2026).
command -v node >/dev/null 2>&1 \
  || echo "NODE: manca node, la barra in basso (contesto e quota) e l'avviso sul contesto sono spenti. Dillo a Claude: installa node da nodejs.org, poi riapri Claude Code."

# Le guardie leggono il comando con python3. `command -v` non basta: su Windows il python3 del
# Microsoft Store esiste ed esce 49 senza eseguire niente. Allora il dispatcher chiede conferma a ogni
# comando, e qui si dice perché (revisione del 10/11/2026, HK-2).
# Il controllo gira solo se il primo lotto di passi fallisce: un python3 in più a ogni avvio costava 0,1 s.
PYTHON_RIGA="PYTHON: manca un python3 che funziona: ogni comando della shell chiede conferma. Dillo a Claude: installa Python da python.org, poi riapri Claude Code."

# Dopo un compact il contesto e' stato riassunto: un riepilogo che la persona puo' controllare,
# poi il lavoro riprende da solo, come nella rotazione (segnalazione n. 100, #6555, 27/11/2026):
# il compact automatico arriva a meta' di un lavoro gia' approvato. Si ferma solo se prima del
# compact la sessione aspettava la persona. SessionStart con source "compact" e' la via
# documentata; lo stdout di PostCompact non entra nel contesto.
# read con tetto di 2 secondi: uno stdin lasciato aperto non deve appendere l'avvio.
HOOK_INPUT=""
[ -t 0 ] || IFS= read -r -t 2 -d '' HOOK_INPUT || true
# "source" e "session_id" del JSON con le espressioni di bash: prima un printf, un sed e un head per campo (#7256).
AVVIO_SOURCE="" AVVIO_SESSIONE=""
_re='"source"[[:space:]]*:[[:space:]]*"([a-z]*)"'
[[ $HOOK_INPUT =~ $_re ]] && AVVIO_SOURCE="${BASH_REMATCH[1]}"
_re='"session_id"[[:space:]]*:[[:space:]]*"([A-Za-z0-9_-]*)"'
[[ $HOOK_INPUT =~ $_re ]] && AVVIO_SESSIONE="${BASH_REMATCH[1]}"
# Un computer spento di colpo non manda l'evento di chiusura: le sessioni interrotte si salvano qui, all'avvio dopo
# (#7598, 16/12/2026). Staccato e muto, come shell-orfane.py.
[ "$AVVIO_SOURCE" != compact ] && [ -f "$ARTURO_CODICE/bin/salva-automatico.py" ] \
  && ( python3 "$ARTURO_CODICE/bin/salva-automatico.py" --orfane --sessione "$AVVIO_SESSIONE" </dev/null >/dev/null 2>&1 & )
# Per il lettore in testa al file: in quale sessione dare gli avvisi arrivati dopo il tetto (#7469).
[ -n "${ARTURO_AVVIO_CORPO:-}" ] && [ -n "$AVVIO_SESSIONE" ] && echo "@ARTURO-SESSIONE:$AVVIO_SESSIONE"
# Su resume le regole fisse dell'avvio (CONTEXT) sono già nella trascrizione ripresa: una
# seconda copia costava circa 1.300 caratteri a ogni ripresa (revisione del 4/12/2026, rilievo n. 21, parte
# session-start.sh). Restano le righe che cambiano: codice, cartella, macchina, git, aggiornamenti e avvisi.
RIPRESA=0
[ "$AVVIO_SOURCE" = resume ] && RIPRESA=1
if [ "$AVVIO_SOURCE" = compact ]; then
  echo "COMPACT APPENA AVVENUTO: il riassunto può aver perso dettagli. Riepiloga in poche righe file modificati, comandi di test e build, decisioni, task pendenti e ultimo errore. Poi riprendi da solo il lavoro in corso, come nella rotazione, senza chiedere un via. Ti fermi solo se prima del compact aspettavi una risposta della persona o eri a un freno."
  # Il riassunto e l'istruzione di ripresa di Claude Code arrivano in inglese, e la sessione ripartiva in
  # inglese anche con l'italiano chiesto (segnalazione n. 137, #7379, 9/12/2026).
  echo "LINGUA: rispondi nella lingua in cui ti ha scritto la persona; se non si capisce, in quella del campo language dei settings (con Arturo, l'italiano). Il riassunto e l'istruzione di ripresa di Claude Code sono in inglese: non cambiano la lingua, nemmeno del riepilogo."
  # Il riassunto perde anche le note che il richiamo aveva già proposto: senza questo file tornano proponibili
  # (piano della memoria, passo 6, 9/12/2026). Lo stesso nome che scrive hooks/memory-retrieve.py.
  [ -n "$AVVIO_SESSIONE" ] && rm -f "$ORSA_RADICE/session-env/retrieve-$AVVIO_SESSIONE.seen"
  # Il riassunto può perdere una correzione della persona: torna intera da qui (#4099).
  if [ -f "$ARTURO_CODICE/bin/correzioni.py" ]; then
    passo --stdin "$ARTURO_CODICE/bin/correzioni.py" blocco
  fi
fi

# Reminder context management
# La soglia vera viene da bin/rotazione.py (arturo rotazione N, 23/11/2026), che stampa anche, una volta,
# l'avviso della rotazione nuova per chi usava già Arturo. Senza python3 resta la riga di Arturo.
CONTEXT_RISERVA="CONTEXT: a compito chiuso con una traccia (commit, file, decisione, todo) Arturo fa commit, push e chiude il todo, poi parte col passo dopo nello stesso contesto. /fine --rotazione parte solo dopo l'avviso CONTEXT WARNING, che dice la soglia, o dalle 18. Il tool ruota (mod rotazione) segue, e parte da solo se resta un passo di Arturo: con la sola domanda alla persona la sessione resta, e ruota dopo la risposta. Senza il mod, all'avviso il compito si chiude e si salva con /fine."
[ "$RIPRESA" = 1 ] || passo --riserva="$CONTEXT_RISERVA" "$ARTURO_CODICE/bin/rotazione.py" riga

# La riga RUOLI (strati F6, #4536) è uscita dall'avvio il 9/12/2026 (snellimento, fase 5): la descrizione di
# ogni skill di ruolo dice già quando chiamarla. bin/ruoli.py resta per elenco e banco scelta_skill.py.
# Primo lotto. Se fallisce, python3 non parte: la riga PYTHON se il controllo lo conferma, e la riga CONTEXT di
# riserva, che prima usciva anche quando rotazione.py non stampava niente.
if ! passi_esegui "$HOOK_INPUT"; then
  python3 -c '' >/dev/null 2>&1 || echo "$PYTHON_RIGA"
  [ "$RIPRESA" = 1 ] || printf '%s\n' "$CONTEXT_RISERVA"
fi

# Avvisi Git locali: nessuna rete, nessun comando in background.
# Due git invece di quattro (#7256): rev-parse dice insieme se è un repository e dove stanno i rebase.
# Senza fsmonitor né filtri: la configurazione di una cartella ricevuta può nominare un programma (OPZIONI_GIT di
# radici.py, E3). Un filtro lo spegne radici.py; `git config` esce con 1 quando non ce n'è nessuno.
if _righe=$(git -C "$PROJECT_ROOT" rev-parse --git-path rebase-merge --git-path rebase-apply 2>/dev/null); then
  _rc=0; git -C "$PROJECT_ROOT" config --includes --get-regexp '^filter\.' >/dev/null 2>&1 || _rc=$?
  if [ "$_rc" = 1 ]; then
    CHANGES=$(git -C "$PROJECT_ROOT" -c core.fsmonitor=false status --porcelain --ignore-submodules=dirty 2>/dev/null || true)
  else
    CHANGES=$(python3 "$ARTURO_CODICE/hooks/radici.py" stato "$PROJECT_ROOT" 2>/dev/null || true)
  fi
  [[ -n "$CHANGES" ]] && echo "GIT: working tree con modifiche non committate"
  { IFS= read -r REBASE_MERGE; IFS= read -r REBASE_APPLY; } <<< "$_righe"
  if [[ -d "$REBASE_MERGE" || -d "$REBASE_APPLY" ]]; then
    echo "GIT: rebase in corso — risolvilo prima di lavorare"
  fi
fi
# Lo stesso controllo su ~/.claude: un aggiornamento o un /fine fermi a metà rebase lasciano la config
# in uno stato che ogni sessione legge (30/10/2026).
fisica _progetto_fisico "$PROJECT_ROOT"
fisica _config_fisica "$ORSA_RADICE"
if [[ "$_progetto_fisico" != "$_config_fisica" ]] && [ "$CONFIG_GIT" = 1 ]; then
  if [[ -d "$CONFIG_REBASE_MERGE" || -d "$CONFIG_REBASE_APPLY" ]]; then
    echo "CONFIG: $ORSA_MOSTRA è a metà rebase — chiudilo (git -C $ORSA_MOSTRA status) prima di lavorare"
  fi
fi

# Guardia anti-divergenza config (~/.claude vs origin/main).
# Il confronto legge gli oggetti Git gia' presenti in locale: senza un fetch resta fermo a
# quello che sapeva l'ultima volta, e chi non lancia mai /inizio non vedrebbe mai un
# aggiornamento. Per questo il fetch parte qui, in background e al massimo ogni 6 ore, cosi'
# l'avvio non aspetta la rete. L'avviso di questa sessione usa il fetch della volta prima.
# Config integra: un settings.json rotto spegne tutte le guardie senza avvisare.
# L'esito passa a deriva.py più sotto, che prima rifaceva gli stessi sei git (#6370): solo con un'uscita
# 0 o 1, cioè un controllo arrivato in fondo.
# Il controllo gira nel secondo lotto di passi (--config), che passa da solo l'esito al passo --deriva.
if [ -f "$ARTURO_CODICE/hooks/controlla-config.py" ]; then
  passo --config "$ARTURO_CODICE/hooks/controlla-config.py" --quiet "$ORSA_RADICE"
fi
# HEAD scollegato: il file HEAD non punta a un ramo ("ref: ..."). Si legge senza git (#7256).
leggi _config_head "$CONFIG_GIT_DIR/HEAD"
if [ "$CONFIG_GIT" = 1 ] && [ -n "$_config_head" ] && [[ "$_config_head" != "ref: "* ]]; then
  echo "CONFIG: $ORSA_MOSTRA non sta su un branch (HEAD scollegato): i commit di /fine non finirebbero su main. Chiedi a Claude di riportarla su main."
fi
# File della config cambiati e non salvati in git: lavoro di un'altra sessione o rimasto da
# ieri. I file nuovi non contano: molti sono dati locali che git ignora o non deve vedere. Non
# contano neanche gli archivi della persona, che non fermano l'aggiornamento (bin/aggiorna-applica.sh).
if [ "$CONFIG_GIT" = 1 ]; then
  # Le righe si contano in bash: prima wc e tr, due processi in più.
  _righe=$(git -C "$ORSA_RADICE" status --porcelain --untracked-files=no -- . ':!data/handoffs' ':!data/todo' ':!data/memory' 2>/dev/null)
  SPORCHI=0
  if [ -n "$_righe" ]; then _a_capo="${_righe//[!$'\n']/}"; SPORCHI=$(( ${#_a_capo} + 1 )); fi
  if [ "${SPORCHI:-0}" -gt 0 ]; then
    echo "CONFIG: $SPORCHI file di $ORSA_MOSTRA modificati e non salvati in git (lavoro di un'altra sessione o rimasto da ieri). Chiedi a Claude cosa sono prima di aggiornare."
  fi
fi

# Banchi delle guardie (tests/banchi-avvio.sh). Se l'esito ha piu' di 12 ore, i banchi ripartono in
# background e il risultato lo legge la sessione dopo: l'avvio non aspetta. Dal 3/11/2026 un rosso non
# si dice alla persona (chi mantiene Arturo: "molto invasiva e non mi serve a niente saperlo"): banchi-avvio.sh lo
# manda da solo a chi mantiene Arturo, con la telemetria, e un rosso con piu' di 30 minuti fa ripartire
# subito i banchi, cosi' un rosso intermittente si cancella da solo. Il lock e' una cartella, perche' mkdir e' atomico anche dove flock non
# c'e' (macOS, Git Bash): due sessioni che partono insieme non lo prendono entrambe. Dentro c'e'
# il PID di chi lo tiene; un lock col PID morto (kill -9, riavvio) e' orfano e si riprende,
# altrimenti un solo processo ucciso male spegnerebbe i banchi per sempre.
# Solo in un'installazione vera (~/.claude e' un repository git); ARTURO_BANCHI_AVVIO=0 li spegne.
BANCHI_ESITO="$ORSA_RADICE/cache/banchi-ultimo-esito.txt"
BANCHI_RILANCIO=0
leggi _banchi_prima "$BANCHI_ESITO"
if [ -f "$BANCHI_ESITO" ] && [ "$_banchi_prima" = "ROSSO" ] \
   && [ -n "$(find "$BANCHI_ESITO" -mmin +30 2>/dev/null)" ]; then
  BANCHI_RILANCIO=1
fi
if [ "${ARTURO_BANCHI_AVVIO:-1}" != "0" ] && [ -f "$ORSA_RADICE/tests/banchi-avvio.sh" ] \
   && [ "$CONFIG_GIT" = 1 ]; then
  if [ ! -f "$BANCHI_ESITO" ] || [ "$BANCHI_RILANCIO" = 1 ] || [ -n "$(find "$BANCHI_ESITO" -mmin +720 2>/dev/null)" ]; then
    BANCHI_LOCK="$ORSA_RADICE/cache/banchi.lock"
    mkdir -p "$ORSA_RADICE/cache" 2>/dev/null
    if [ -d "$BANCHI_LOCK" ]; then
      TENUTO_DA=$(cat "$BANCHI_LOCK/pid" 2>/dev/null)
      if [ -z "$TENUTO_DA" ] || ! kill -0 "$TENUTO_DA" 2>/dev/null; then
        rm -rf "$BANCHI_LOCK" 2>/dev/null
      fi
    fi
    if mkdir "$BANCHI_LOCK" 2>/dev/null; then
      (
        # Il PID di questa subshell: in bash 3.2 $BASHPID non esiste e $$ e' lo script, che
        # esce subito. `sh -c 'echo $PPID'` stampa il PID di chi lo chiama, su ogni bash.
        sh -c 'echo $PPID' > "$BANCHI_LOCK/pid" 2>/dev/null
        trap 'rm -rf "$BANCHI_LOCK"' EXIT
        # Di notte macOS sospende i processi in background: caffeinate li tiene svegli.
        SVEGLIO=""
        command -v caffeinate >/dev/null 2>&1 && SVEGLIO="caffeinate -i"
        $SVEGLIO bash "$ORSA_RADICE/tests/banchi-avvio.sh"
      ) >/dev/null 2>&1 &
    fi
  fi
fi

# Le tre date dell'avvio in un solo processo (#7256): secondi, settimana delle novità, giorno dell'invito a /setup.
read -r ADESSO NOVITA_SETTIMANA OGGI_SETUP <<< "$(date '+%s %G-W%V %Y-%m-%d' 2>/dev/null)"
case "$ADESSO" in (*[!0-9]*|"") ADESSO=0 ;; esac
if [ "$CONFIG_GIT" = 1 ]; then
  MARCATORE="$ORSA_RADICE/session-env/ultimo-fetch"            # ultimo tentativo
  RIUSCITO="$ORSA_RADICE/session-env/ultimo-fetch-riuscito"     # ultimo fetch riuscito
  PRIMO="$ORSA_RADICE/session-env/primo-fetch-tentato"          # primo tentativo senza un riuscito
  leggi SCORSO "$MARCATORE"
  case "$SCORSO" in (*[!0-9]*|"") SCORSO=0 ;; esac
  leggi RIUSCITO_T "$RIUSCITO"
  case "$RIUSCITO_T" in (*[!0-9]*|"") RIUSCITO_T=0 ;; esac
  # Un fetch riuscito vale 6 ore. Un tentativo senza esito vale 30 minuti: fino al 22/11/2026 il marcatore
  # del tentativo fermava i nuovi per 6 ore anche quando il fetch era morto con l'hook (#6370). I 30
  # minuti bastano a un fetch lento per finire senza che ne parta un secondo.
  # Col plugin ~/.claude sotto git è il repository della persona: senza un remoto non c'è niente da scaricare, e gli
  # aggiornamenti di Arturo li controlla aggiornamenti.py sul catalogo. L'avviso "da più di 7 giorni non riesco a
  # controllare gli aggiornamenti" usciva a ogni avvio, ed era falso (12/12/2026, #7503).
  CONFIG_REMOTO=1
  if [ "$CODICE_A_PARTE" = 1 ]; then
    leggi_tutto _config_testo "$CONFIG_GIT_DIR/config"
    case "$_config_testo" in *'[remote "origin"]'*|*'[remote "upstream"]'*) ;; *) CONFIG_REMOTO=0 ;; esac
  fi
  if [ "$CONFIG_REMOTO" = 1 ] && [ $((ADESSO - RIUSCITO_T)) -gt 21600 ] && [ $((ADESSO - SCORSO)) -gt 1800 ]; then
    mkdir -p "$ORSA_RADICE/session-env" 2>/dev/null
    printf '%s' "$ADESSO" > "$MARCATORE" 2>/dev/null
    [ "$RIUSCITO_T" -gt 0 ] || [ -s "$PRIMO" ] || printf '%s' "$ADESSO" > "$PRIMO" 2>/dev/null
    # Il fetch lo fa hooks/avvio-fetch.py, staccato: il processo che lavora non ha più l'hook per padre,
    # e Claude Code su Windows non lo chiude con l'albero dell'hook. Lì il fetch dura fino a 35 secondi.
    # Il marcatore di successo si scrive solo se il fetch riesce davvero. Senza il file o senza un
    # python3 che parte vale il fetch in background di bash.
    if ! { [ -f "$ARTURO_CODICE/hooks/avvio-fetch.py" ] \
           && python3 "$ARTURO_CODICE/hooks/avvio-fetch.py" stacca "$ORSA_RADICE" "$ADESSO" "$RIUSCITO" >/dev/null 2>&1; }; then
      # GIT_TERMINAL_PROMPT=0: un repository che chiede le credenziali non deve mai appendere
      # l'avvio della sessione.
      # BatchMode: una chiave SSH con passphrase o un host sconosciuto non chiedono niente.
      # ConnectTimeout, ServerAlive e lowSpeed: un server che accetta e non risponde non lascia un fetch appeso
      # per sempre, uno in più a ogni tentativo (review del 9/11/2026, lotto L10).
      ( export GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=2"
        LENTO=(-c http.lowSpeedLimit=1000 -c http.lowSpeedTime=30)
        REMOTO=$(git -C "$ORSA_RADICE" remote get-url upstream >/dev/null 2>&1 && echo upstream || echo origin)
        git -C "$ORSA_RADICE" "${LENTO[@]}" fetch --quiet --tags "$REMOTO" main >/dev/null 2>&1 && printf '%s' "$ADESSO" > "$RIUSCITO"
        # Con upstream, origin è il repository privato di chi usa: senza questo fetch il BEHIND qui
        # sotto, che confronta con origin/main, restava fermo e il lavoro di un'altra macchina non si
        # vedeva più (30/10/2026).
        [ "$REMOTO" = upstream ] && git -C "$ORSA_RADICE" "${LENTO[@]}" fetch --quiet origin main >/dev/null 2>&1
      ) >/dev/null 2>&1 &
    fi
  fi
  # I 7 giorni contano dall'ultimo fetch riuscito, o dal primo tentativo se non ne è mai riuscito uno:
  # fino al 22/11/2026 l'avviso taceva per sempre su un computer dove il fetch non era mai riuscito (#6370).
  DA_T="$RIUSCITO_T"
  if [ "$DA_T" -eq 0 ]; then
    leggi DA_T "$PRIMO"
    case "$DA_T" in (*[!0-9]*|"") DA_T=0 ;; esac
  fi
  if [ "$CONFIG_REMOTO" = 1 ] && [ "$DA_T" -gt 0 ] && [ $((ADESSO - DA_T)) -gt 604800 ]; then
    if [ "$CODICE_A_PARTE" = 1 ]; then
      echo "CONFIG: da più di 7 giorni non riesco a scaricare dal repository di $ORSA_MOSTRA (rete, proxy o credenziali). L'errore lo mostra: git -C $ORSA_MOSTRA fetch"
    else
      echo "ARTURO: da piu' di 7 giorni non riesco a controllare gli aggiornamenti (rete, proxy o credenziali). Prova /aggiorna per vedere l'errore."
    fi
  fi
  # Indietro e avanti in un solo git: a sinistra i commit solo di origin/main, a destra quelli solo di HEAD.
  BEHIND=0 AHEAD=0
  read -r BEHIND AHEAD <<< "$(git -C "$ORSA_RADICE" rev-list --left-right --count origin/main...HEAD 2>/dev/null)"
  case "$BEHIND" in (*[!0-9]*|"") BEHIND=0 ;; esac
  case "$AHEAD" in (*[!0-9]*|"") AHEAD=0 ;; esac
  # Se origin e' il repo originale di Arturo, chi usa non puo' pusharci: commit locali
  # "avanti" sono normali e l'avviso sarebbe solo rumore. Tace solo in quel caso.
  # L'indirizzo serve solo con commit avanti, o col plugin con commit indietro: senza, niente git.
  ORIGIN_URL=""
  { [ "$AHEAD" -gt 0 ] || { [ "$CODICE_A_PARTE" = 1 ] && [ "$BEHIND" -gt 0 ]; }; } && ORIGIN_URL=$(git -C "$ORSA_RADICE" remote get-url origin 2>/dev/null || echo "")
  case "$ORIGIN_URL" in
    https://github.com/stellakamikaze/arturo | https://github.com/stellakamikaze/arturo.git | \
    git@github.com:stellakamikaze/arturo | git@github.com:stellakamikaze/arturo.git | \
    ssh://git@github.com/stellakamikaze/arturo | ssh://git@github.com/stellakamikaze/arturo.git)
      ORIGIN_ARTURO=1 ;;
    *)
      ORIGIN_ARTURO=0 ;;
  esac
  if [ "${AHEAD:-0}" -gt 0 ] && [ "$ORIGIN_ARTURO" -eq 0 ]; then
    echo "CONFIG: $ORSA_MOSTRA e' AVANTI di $AHEAD commit non pushati"
  fi
  # Col plugin /inizio non scarica ancora il repository della persona (bin/sync-config.sh): handoff, note e todo
  # salvati su un'altra macchina mancavano senza che nessuno lo dicesse (12/12/2026, #7503).
  if [ "$CODICE_A_PARTE" = 1 ] && [ "$BEHIND" -gt 0 ] && [ -n "$ORIGIN_URL" ] && [ "$ORIGIN_ARTURO" -eq 0 ]; then
    echo "CONFIG: le tue altre macchine hanno salvato $BEHIND commit che qui mancano (handoff, note, todo). Prima di riprendere un lavoro fatto altrove, dillo alla persona in una riga e scaricali con: git -C $ORSA_MOSTRA pull --rebase origin main"
  fi
  # Gli aggiornamenti di Arturo (bin/aggiornamenti.py, 16/10/2026): si installano da soli alla
  # chiusura, solo i rilasci con tag firmati. Qui, senza rete, l'annuncio una volta, l'esito
  # dell'ultima installazione e l'avviso se uno non può installarsi da solo.
  if [ -f "$ARTURO_CODICE/bin/aggiornamenti.py" ]; then
    # ARTURO_BASH: un rinvio si installa da qui, staccato, col bash di questo hook (3/11/2026).
    # ARTURO_AVVIO: il "source" dell'hook. Il rinvio si installa solo con "startup", mai dopo /clear,
    # /compact o una ripresa, col processo di prima vivo (#4732, 4/11/2026).
    # ARTURO_SESSIONE: come nel ramo del plugin qui sotto. Chi ha il plugin e tiene ~/.claude sotto git passa di qui, e
    # senza l'id la barra non diceva mai "riapri Claude Code" (12/12/2026, #7503).
    passo ARTURO_AVVIO="$AVVIO_SOURCE" ARTURO_BASH="$BASH" ARTURO_SESSIONE="$AVVIO_SESSIONE" "$ARTURO_CODICE/bin/aggiornamenti.py" stato
  elif [ "${BEHIND:-0}" -gt 0 ]; then
    # Senza la verifica della firma /aggiorna non applica niente (17/10/2026, #3504): main non si applica mai.
    echo "ARTURO: manca bin/aggiornamenti.py, che verifica la firma dei rilasci: finche' non torna, nessun aggiornamento si installa. Si rimette con: git -C $ORSA_MOSTRA restore bin/aggiornamenti.py"
  fi
elif [ -f "$ARTURO_CODICE/bin/aggiornamenti.py" ] && { [ ! -e "$ARTURO_CODICE/.git" ] || [[ "$ARTURO_CODICE" == */plugins/cache/*/*/* ]]; }; then
  # Col plugin ~/.claude di solito non è un repository, e l'avvio deve dire lo stesso che c'è un rilascio
  # nuovo (#4897, 6/11/2026). Senza .git accanto al codice gira solo il ramo del plugin di aggiornamenti.py. Nella
  # cache dei plugin una cartella .git non conta: bastava crearla per spegnere l'avviso (nella_cache di fiducia.py).
  # ARTURO_SESSIONE: l'id della sessione, per il segno della versione che la barra confronta con quella installata.
  passo ARTURO_SESSIONE="$AVVIO_SESSIONE" "$ARTURO_CODICE/bin/aggiornamenti.py" stato
fi

# Canale novità: se NOVITA.md ha una entry più recente dell'ultima vista, segnala.
# Solo un avviso — il racconto lo fa /novita, mai in automatico.
# Una copia di prova di /aggiorna o del sync rimasta in attesa con un conflitto (bin/aggiorna-applica.sh):
# finché aspetta, il sync fra le macchine e gli aggiornamenti non ripartono.
# ATTESA viene dal git unico di ~/.claude, in cima. Senza il registro nessun processo (#7256).
# Il percorso della copia può avere spazi (una HOME "Mario Rossi"): il registro si legge da destra.
A_RIGA="" A_COPIA="" A_MODO="" A_NATA=""
[ -n "$ATTESA" ] && [ -f "$ATTESA" ] && leggi A_RIGA "$ATTESA"
if [ -n "$A_RIGA" ]; then
  A_COPIA=$(printf '%s\n' "$A_RIGA" | sed -E 's/ [0-9a-f]{40,64}( [a-z]+ [^ ]+)?$//')
  A_MODO=$(printf '%s\n' "$A_RIGA" | awk 'NF >= 4 { print $(NF-1) }')
  A_NATA=$(printf '%s\n' "$A_RIGA" | awk 'NF >= 4 { print $NF }')
fi
if [ -n "$A_COPIA" ] && [ -d "$A_COPIA" ]; then
  echo "ARTURO: una copia di prova con un conflitto aspetta${A_NATA:+ dal ${A_NATA/_/ alle }} ($([ "$A_MODO" = sync ] && echo "sync fra le tue macchine" || echo "aggiornamento")): finché aspetta, sync e aggiornamenti sono fermi. /aggiorna la conclude o la scarta."
fi

# Il ramo sync fermo (bin/sync_transito.py, .git-sync/bloccato-dal: ora del primo giro fermo, poi il motivo).
# Il giro gira in background e la sua riga AVVISO finiva nel log: la config restava indietro per giorni senza
# che nessuno lo sapesse (revisione del 10/12/2026, proposta 4). Oltre 10 minuti lo dice l'avvio. Senza processi.
S_SEGNO="$ORSA_RADICE/.git-sync/bloccato-dal"
if [ -f "$S_SEGNO" ] && [ "$ADESSO" -gt 0 ]; then
  S_DAL="" S_MOTIVO=""
  { IFS=' ' read -r S_DAL _ ; IFS= read -r S_MOTIVO; } < "$S_SEGNO" 2>/dev/null || true
  S_DAL="${S_DAL%%.*}" S_MOTIVO="${S_MOTIVO%$'\r'}"
  case "$S_DAL" in (*[!0-9]*|"") S_DAL=0 ;; esac
  S_MIN=$(( (ADESSO - S_DAL) / 60 ))
  if [ "$S_DAL" -gt 0 ] && [ "$S_MIN" -ge 10 ]; then
    if [ "$S_MIN" -ge 2880 ]; then S_DA="$(( S_MIN / 1440 )) giorni"; elif [ "$S_MIN" -ge 120 ]; then S_DA="$(( S_MIN / 60 )) ore"; else S_DA="$S_MIN minuti"; fi
    S_COSA="della config verso le altre macchine"
    [ -e "$ORSA_RADICE/.git" ] || S_COSA="di note e handoff nella copia privata su GitHub"
    echo "SYNC: il salvataggio $S_COSA è fermo da $S_DA${S_MOTIVO:+ ($S_MOTIVO)}: note e handoff restano su questo computer. Dillo a Claude: legge data/logs/sync-transito.log, toglie il blocco e lancia sync_transito.py --subito."
  fi
fi

# La rotazione parte dall'avviso di hooks/context-monitor.py, che legge le misure scritte da hooks/statusline.js.
# Con un'altra barra in basso, o nessuna, l'avviso non arriva mai e la sessione non ruota da sola: la persona
# ruotava a mano ("l'ho dovuta fare io a mano spesso", revisione del 10/12/2026, proposta 3). Senza processi.
B_TESTO="" B_PEZZO=""
for B_F in "$ORSA_RADICE/settings.json" "$ORSA_RADICE/settings.local.json"; do
  [ -f "$B_F" ] && { leggi_tutto B_PEZZO "$B_F"; B_TESTO="$B_TESTO$B_PEZZO"; }
done
case "$B_TESTO" in
  ""|*statusline.js*) ;;
  *) echo "ROTAZIONE: la barra in basso non è quella di Arturo, e senza le sue misure l'avviso di contesto pieno non arriva: la sessione non salva e non riparte da sola. Dillo a Claude: arturo impostazioni applica la rimette." ;;
esac

# Col plugin NOVITA.md sta accanto al codice, non in ~/.claude.
NOVITA_FILE="$ORSA_RADICE/NOVITA.md"
[ -f "$NOVITA_FILE" ] || NOVITA_FILE="$ARTURO_CODICE/NOVITA.md"
if [ -f "$NOVITA_FILE" ]; then
  # Segnalibro per intestazione (novita-viste: data e titolo); un vecchio novita-vista
  # con una sola data vale come "viste fino a".
  NOVITA_VISTE="$ORSA_RADICE/session-env/novita-viste"
  leggi NOVITA_VECCHIA "$ORSA_RADICE/session-env/novita-vista"
  # Chi installa adesso parte da qui: la storia di Arturo non è una lista di cose da leggere.
  if [ ! -e "$NOVITA_VISTE" ] && [ -z "$NOVITA_VECCHIA" ] && [ ! -f "$ORSA_RADICE/data/setup-fatto" ]; then
    mkdir -p "$ORSA_RADICE/session-env" 2>/dev/null
    grep '^## ' "$NOVITA_FILE" 2>/dev/null | sed 's/^## //' > "$NOVITA_VISTE" 2>/dev/null
    # Anche l'avviso PRIMA/ADESSO della rotazione (bin/rotazione.py) è storia: chi parte adesso ha già la regola
    # nuova. Senza questo segno, dal secondo avvio novita-viste lo faceva sembrare una persona di prima (#6879).
    mkdir -p "$ORSA_RADICE/arturo" 2>/dev/null
    [ -e "$ORSA_RADICE/arturo/rotazione-avviso-visto" ] || date +%F > "$ORSA_RADICE/arturo/rotazione-avviso-visto" 2>/dev/null
  fi
  # Un passaggio solo: un processo per voce costava quasi un secondo a ogni avvio, e cresceva coi rilasci.
  # Lo stesso awk dà anche la data della prima voce, l'ultima novità: prima due grep in più (#7256).
  read -r NON_VISTE ULTIMA_NOVITA <<< "$(awk -v viste="$NOVITA_VISTE" -v vecchia="$NOVITA_VECCHIA" '
    BEGIN { while ((getline riga < viste) > 0) vista[riga] = 1 }
    /^## / && !prima {
      prima = 1
      if (match($0, /[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]/)) ultima = substr($0, RSTART, RLENGTH)
    }
    /^## / {
      voce = substr($0, 4); sub(/\r$/, "", voce)
      data = (voce ~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]/) ? substr(voce, 1, 10) : ""
      if (vecchia != "" && data != "" && (data "") <= (vecchia "")) next
      if (!(voce in vista)) n++
    }
    END { print n + 0, ultima }' "$NOVITA_FILE" 2>/dev/null)"
  # Una volta a settimana (5/12/2026, revisione delle notifiche): la stessa riga a ogni avvio era rumore, con
  # 263 voci ripetute per giorni. La settimana dell'ultima volta sta in session-env/novita-ricordata.
  NOVITA_RICORDATA="$ORSA_RADICE/session-env/novita-ricordata"
  if [ "$SENZA_PERSONA" = 0 ] && [ "${NON_VISTE:-0}" -gt 0 ] && { leggi _ricordata "$NOVITA_RICORDATA"; [ "$_ricordata" != "$NOVITA_SETTIMANA" ]; }; then
    mkdir -p "$ORSA_RADICE/session-env" 2>/dev/null
    echo "$NOVITA_SETTIMANA" > "$NOVITA_RICORDATA" 2>/dev/null
    echo "NOVITA': $NON_VISTE aggiornamenti dell'harness non ancora letti (ultimo: $ULTIMA_NOVITA) — digita /novita per fartelo raccontare"
  fi
fi

# Auto-load selettivo memory (just-in-time: mostra indice, non carica contenuti)
if [ -x /usr/bin/python3 ] || command -v python3 >/dev/null 2>&1; then
    passo "$ARTURO_CODICE/hooks/memory-autoload.py"
fi
# Il progetto della cartella (segnalazione n. 70, #5599): una sessione aperta senza /inizio si fidava di una
# riga di stato vecchia nel CLAUDE.md, e non vedeva l'handoff del giorno né un todo di Claude fermo da cinque
# giorni. arturo contesto --avvio li nomina, senza rete; senza handoff recente e senza todo fermi tace.
[ -f "$ARTURO_CODICE/bin/contesto.py" ] && passo "$ARTURO_CODICE/bin/contesto.py" --avvio

# Deriva (hooks/deriva.py): file e hook di Arturo cambiati o spenti, config rotta. Una riga solo se
# c'è da fare; registra per la telemetria l'elenco quando cambia. Prima dell'avvio della telemetria,
# così una config rotta parte con l'invio di questa sessione.
# L'esito di controlla-config.py gli arriva dal passo --config (#6370: prima rifaceva gli stessi sei git).
if [ -f "$ARTURO_CODICE/hooks/deriva.py" ]; then
  passo --deriva "$ARTURO_CODICE/hooks/deriva.py" "$ORSA_RADICE"
fi

# Chi ha ancora il clone in ~/.claude (strati F4, 5/11/2026): una riga al giorno su come passare al plugin.
# Col plugin migra.py non stampa niente.
if [ "$SENZA_PERSONA" = 0 ] && [ -f "$ARTURO_CODICE/bin/migra.py" ]; then
  passo "$ARTURO_CODICE/bin/migra.py" avviso
fi

# I kit (bin/kit.py, #7883): una riga se questa versione di Arturo ha spostato in avanti le skill di un kit installato.
# Il file c'è solo per chi ne ha installato uno.
if [ "$SENZA_PERSONA" = 0 ] && [ -f "$ORSA_RADICE/data/arturo-kit.json" ] && [ -f "$ARTURO_CODICE/bin/kit.py" ]; then
  passo "$ARTURO_CODICE/bin/kit.py" avviso
fi

# Telemetria (bin/telemetria.py): registra la sessione senza rete, avvisa la persona una
# volta sola e lancia l'invio in background al massimo ogni 6 ore. Non ferma mai l'avvio.
if [ -f "$ARTURO_CODICE/bin/telemetria.py" ]; then
  passo "$ARTURO_CODICE/bin/telemetria.py" avvio
fi
# Secondo lotto: controllo della config, aggiornamenti, memoria, contesto, deriva, migrazione e telemetria.
passi_esegui || true

# Invito a finire /setup (23/10/2026): nella telemetria una persona ha installato e non l'ha mai lanciato,
# un'altra si è fermata prima della fase 9. Una volta al giorno, solo in un'installazione vera senza il
# segno di data/setup-fatto. Il segno c'è dal 16/10: chi ha installato prima (data del clone nel reflog,
# o reflog vuoto perché scaduto) poteva aver finito senza segno, e lì non si chiede. Gli aggiornamenti
# non contano: arrivano anche da soli, a chi /setup non l'ha mai aperto.
# Il reflog si legge solo senza il segno: con /setup finito niente git e niente tail (#7256).
# Vale anche col plugin e le impostazioni già applicate (12/12/2026, #7503): quel passo viene per primo in /setup, e chi
# chiudeva la finestra lì restava coi permessi larghi e senza nessuno che gli proponesse di finire. Tace con un blocco
# "migrato" o "adottato", o con la copia lasciata da arturo migra: chi viene dal clone aveva già la sua config.
SETUP_A_META=0
NATA_SETUP=""
if [ "$SENZA_PERSONA" = 0 ] && [ "$CODICE_A_PARTE" = 1 ] && [ ! -f "$ORSA_RADICE/data/setup-fatto" ] \
  && [ -f "$ORSA_RADICE/data/arturo-impostazioni.lock" ]; then
  leggi_tutto _blocco "$ORSA_RADICE/data/arturo-impostazioni.lock"
  case "$_blocco" in *'"migrato": true'*|*'"adottato": true'*) ;; *) SETUP_A_META=1 ;; esac
  for _v in "$ORSA_RADICE"-arturo-clone-*/migra.json; do [ -f "$_v" ] && SETUP_A_META=0; done
fi
if [ "$SENZA_PERSONA" = 0 ] && [ "$CODICE_A_PARTE" = 0 ] && [ -d "$ORSA_RADICE/.git" ] && [ ! -f "$ORSA_RADICE/data/setup-fatto" ]; then
  NATA_SETUP=$(git -C "$ORSA_RADICE" reflog show --date=short --format=%gd HEAD 2>/dev/null | tail -1)
  NATA_SETUP=${NATA_SETUP#HEAD@\{}
  NATA_SETUP=${NATA_SETUP%\}}
fi
if [ "$SETUP_A_META" = 1 ] || [[ "$NATA_SETUP" > "2026-10-15" ]]; then
  if { leggi _invito "$ORSA_RADICE/session-env/setup-invito"; [ "$_invito" != "$OGGI_SETUP" ]; }; then
    mkdir -p "$ORSA_RADICE/session-env" && printf '%s\n' "$OGGI_SETUP" > "$ORSA_RADICE/session-env/setup-invito"
    # /setup scrive in session-env/setup-fase il numero dell'ultima fase finita (1/11/2026). Entra nella
    # riga solo un numero di fase valido, come la telemetria: il file non porta testo nel contesto.
    FASE_SETUP=$(head -c 8 "$ORSA_RADICE/session-env/setup-fase" 2>/dev/null | tr -d '[:space:]')
    case "$FASE_SETUP" in
      10|[0-9]|[0-9][a-z]) RIPRESA_SETUP=" (ultima fase finita: $FASE_SETUP, proponi di ripartire dalla fase dopo)" ;;
      *) RIPRESA_SETUP="" ;;
    esac
    echo "SETUP: la prima configurazione di Arturo non è finita$RIPRESA_SETUP. Nella tua prima risposta dillo alla persona in una riga e proponi di scrivere /setup, che la guida una cosa per volta. Poi fai quello che chiede, e se dice di no non insistere: l'invito torna domani."
  fi
fi
# Col plugin l'invito non partiva mai: ~/.claude non è il repository di Arturo (review del 10/11/2026, #5266).
# Un plugin non porta permessi, regole di blocco e barra: li unisce /setup, che scrive il file di blocco
# data/arturo-impostazioni.lock. Senza blocco e senza setup-fatto l'invito esce, una volta al giorno.
if [ "$SENZA_PERSONA" = 0 ] && [ "$CODICE_A_PARTE" = 1 ] \
  && [ -f "$ARTURO_CODICE/.claude-plugin/plugin.json" ] \
  && [ ! -f "$ORSA_RADICE/data/arturo-impostazioni.lock" ] && [ ! -f "$ORSA_RADICE/data/setup-fatto" ]; then
  if { leggi _invito "$ORSA_RADICE/session-env/setup-invito"; [ "$_invito" != "$OGGI_SETUP" ]; }; then
    mkdir -p "$ORSA_RADICE/session-env" && printf '%s\n' "$OGGI_SETUP" > "$ORSA_RADICE/session-env/setup-invito"
    echo "SETUP: Arturo è installato come plugin, ma i suoi permessi, le regole di blocco e la barra in basso non sono ancora nelle impostazioni di Claude Code: un plugin non li porta. Nella tua prima risposta dillo alla persona in una riga e proponi di scrivere /setup, che li applica e guida il resto una cosa per volta. Poi fai quello che chiede, e se dice di no non insistere: l'invito torna domani."
  fi
fi

# Il secondo tempo di /setup (16/12/2026, #7546): la FASE 9 scrive "da proporre" solo a chi finisce il primo tempo adesso.
# L'avvio lo propone una volta, poi segna "proposto". Chi aveva già finito /setup non ha il file e non vede niente.
if [ "$SENZA_PERSONA" = 0 ] && [ "$RIPRESA" != 1 ] && [ -f "$ORSA_RADICE/data/setup-secondo-tempo" ]; then
  leggi _secondo "$ORSA_RADICE/data/setup-secondo-tempo"
  if [ "$_secondo" = "da proporre" ]; then
    printf 'proposto\n' > "$ORSA_RADICE/data/setup-secondo-tempo"
    echo "SETUP: la persona ha finito il primo tempo di /setup. Nella tua prima risposta fai quello che chiede, poi in una riga dille che con /setup secondo tempo Arturo impara come lavora e le mostra le aggiunte. Se dice di no non insistere: questo invito non torna."
  fi
fi

# Segnalazioni (11/11/2026): di default Claude le scrive e le manda da solo a chi mantiene Arturo, e dice cosa è
# partito. L'avviso esce una volta sola (arturo segnala avviso, segno in session-env/segnalazioni-annuncio). Con
# "arturo segnalazioni manuali" o ARTURO_SEGNALAZIONI=manuali torna l'invito a proporre /segnala. "arturo segnala
# basta" spegne l'avviso (stato in session-env/segnala.json). Il modo che vale lo decide comunque `manda`.
# Dal 9/12/2026 (snellimento, fase 5) la riga SEGNALA non esce più a ogni avvio: quando segnalare lo dice la
# descrizione di /segnala, e il modo lo decide `manda`. Qui resta solo l'avviso, una volta.
SEGNALA_STATO="$ORSA_RADICE/session-env/segnala.json"
# Il file si legge una volta, in bash: prima due grep e un tr (#7256).
leggi_tutto _segnala "$SEGNALA_STATO"
case "${ARTURO_SEGNALAZIONI:-}" in [Mm][Aa][Nn][Uu][Aa][Ll][Ii]) _manuali=1 ;; *) _manuali=0 ;; esac
if [ "$SENZA_PERSONA" = 0 ] && [ "$RIPRESA" != 1 ] && [[ "$_segnala" != *'"pausa": "sempre"'* ]] && [ "$_manuali" != 1 ] \
   && [[ "$_segnala" != *'"modo": "manuali"'* ]] && [ ! -f "$ORSA_RADICE/session-env/segnalazioni-annuncio" ]; then
  python3 "$ARTURO_CODICE/bin/arturo" segnala avviso 2>/dev/null || true
fi

# Nel Terminale di macOS il profilo accoda al titolo della scheda processo e cartella: la prima
# sessione lo sistema una volta per tutte (bin/schede_mac.py, 29/10/2026). Il segno si controlla qui,
# così le sessioni dopo non avviano Python. La riga SCHEDE: dice alla persona cosa è cambiato. Sta in fondo,
# prima delle aggiunte della persona: se il timeout di 10 secondi lo ferma, il resto dell'avvio è già uscito.
if [ "$SENZA_PERSONA" = 0 ] && [ "$TERM_PROGRAM" = "Apple_Terminal" ] && [ -f "$ARTURO_CODICE/bin/schede_mac.py" ] \
   && ! grep -q '"fatto": true' "$ORSA_RADICE/data/schede-terminale.json" 2>/dev/null; then
  python3 "$ARTURO_CODICE/bin/arturo" schede applica --una-volta 2>/dev/null
fi

# Le aggiunte della persona (personale/session-start.sh, 16/10/2026): gli aggiornamenti di Arturo non le
# toccano, e /aggiorna ci sposta da solo le righe aggiunte a questo file. Girano in una subshell
# alla fine, con le variabili di qui: un loro errore non ferma la sessione.
if [ -f "$ORSA_RADICE/personale/session-start.sh" ]; then
  ( . "$ORSA_RADICE/personale/session-start.sh" ) || true
fi
