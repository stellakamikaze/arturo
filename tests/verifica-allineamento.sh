#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# Una sessione di Claude col plugin esporta ARTURO_CODICE in ogni comando: i banchi lo erediterebbero e
# crederebbero di girare col plugin anche nelle installazioni a clone (10/11/2026). Chi lo vuole lo mette lui.
# Esce anche la sua cartella bin dal PATH: un banco che chiama `arturo` per nome (hooks/inject-now.sh, i
# comandi) proverebbe il codice del plugin installato, non questo repository (#5206).
if [[ -n "${ARTURO_CODICE:-}" ]]; then
  PATH=$(printf '%s' "$PATH" | tr ':' '\n' | { grep -vxF -e "${ARTURO_CODICE%/}/bin" -e "${ARTURO_CODICE%/}/bin/" || true; } | paste -sd: -)
  export PATH
fi
unset ARTURO_CODICE CLAUDE_PLUGIN_ROOT CLAUDE_ENV_FILE
# Neppure la seconda config: CLAUDE_CONFIG_DIR vince sulla HOME di prova, e i banchi scrivevano nel profilo vero di
# chi lancia il gate (13/12/2026, #7523, T06). Un banco che prova due config la mette lui.
unset CLAUDE_CONFIG_DIR
# Neppure il terminale della sessione: gli hook di prova ci scrivevano lo stato, e Volta suonava (11/12/2026).
unset HC_TERMINAL_ID CLAUDE_JOB_DIR CLAUDE_CODE_SESSION_ID
# --rossi rifà solo i lavori rossi dell'ultimo giro (tests/esegui_gate.py); --toccati fa girare solo i
# lavori con una fonte fra i file cambiati. Servono a chi corregge, e stampano PARZIALE perché un
# rilascio vuole un giro completo verde (docs/manutenzione.md). Le controprove con banco, fonti e base
# uguali all'ultima verde si saltano: --rilascio, o ARTURO_GATE_RILASCIO=1, le rifà tutte.
PARZIALE_MODO=""
RILASCIO=""
for arg in "$@"; do
  case "$arg" in
    --rossi|--toccati) PARZIALE_MODO=$arg ;;
    --rilascio) RILASCIO=--rilascio ;;
    *) echo "FAIL: argomento sconosciuto $arg (--rossi, --toccati, --rilascio)" >&2; exit 2 ;;
  esac
done
[[ "${ARTURO_GATE_RILASCIO:-}" == 1 ]] && RILASCIO=--rilascio
# La base di --toccati (5/12/2026): ARTURO_GATE_BASE, o il merge-base con origin/dev. Con HEAD un ramo coi cambi
# già in commit dava un giro vuoto e verde. Senza origin/dev e senza la variabile il gate si ferma qui.
if [[ "$PARZIALE_MODO" == --toccati ]]; then
  ARTURO_GATE_BASE=$(python3 -B "$ROOT/tests/esegui_gate.py" base --root "$ROOT") || exit 2
  export ARTURO_GATE_BASE
fi
# ARTURO_GATE_PARTE=I/N (24/11/2026): la CI divide i lavori su N computer per sistema (.github/workflows/gate.yml).
# La parte I fa girare solo i suoi lavori (tests/esegui_gate.py --parte); server, shell, js e audit girano nella
# parte 1. Senza la variabile c'è una parte sola, come sul Mac di chi lancia il gate a mano.
PARTE="${ARTURO_GATE_PARTE:-}"
unset ARTURO_GATE_PARTE
[[ -z "$PARTE" || "$PARTE" =~ ^[0-9]+/[0-9]+$ ]] || { echo "FAIL: ARTURO_GATE_PARTE=$PARTE: serve I/N" >&2; exit 2; }
for tool in bash python3 git node; do
  command -v "$tool" >/dev/null 2>&1 || { echo "FAIL: $tool mancante" >&2; exit 1; }
done
python3 -c 'import yaml' >/dev/null 2>&1 || { echo "FAIL: PyYAML mancante" >&2; exit 1; }
# Un Python fino alla 3.11: lì argparse toglie "--" da `--motivo=--`, e U04 lo prova sulla CLI vera.
PYTHON_VECCHIO=""
for py in python3.8 python3.9 python3.10 python3.11 /usr/bin/python3; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(0 if (3, 8) <= sys.version_info[:2] <= (3, 11) else 1)' 2>/dev/null; then
    PYTHON_VECCHIO=$(command -v "$py"); break
  fi
done
[[ -n "$PYTHON_VECCHIO" ]] || { echo "FAIL: serve un Python dalla 3.8 alla 3.11 per U04 (il motivo \"--\" sui Python vecchi)" >&2; exit 1; }
echo "PYTHON_VECCHIO=$PYTHON_VECCHIO"
# Il minimo dichiarato, Python 3.8 (PY38_BANCHI più sotto). Senza python3.8 nel PATH vale quello di uv
# (uv python install 3.8): si cerca qui, prima che HOME diventi quella di prova.
PY38=$(command -v python3.8 || true)
[[ -n "$PY38" ]] || ! command -v uv >/dev/null 2>&1 || PY38=$(uv python find 3.8 2>/dev/null || true)
# Il pannello /dafare si prova con Claude Code vero (validate, test, claude -p): senza, il gate fallisce.
command -v claude >/dev/null 2>&1 || {
  echo "FAIL: claude mancante: il gate prova il pannello /dafare con claude plugin validate, claude plugin test e claude -p" >&2
  exit 1
}

# Un solo gate completo per macchina (#4360): due gate insieme si pestano e danno rossi che da soli
# passano. Il lucchetto si prende prima di cambiare HOME e TMPDIR, così due gate vedono lo stesso.
# shellcheck source=../bin/gate-lucchetto.sh
source "$ROOT/bin/gate-lucchetto.sh"
gate_lucchetto_prendi "${ARTURO_GATE_LUCCHETTO:-${TMPDIR:-/tmp}/arturo-gate.lucchetto}" \
  "$ROOT ($(git -C "$ROOT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?'))" || exit 1
trap gate_lucchetto_lascia EXIT
trap 'exit 130' INT TERM

# La cartella del gate sta fuori da ogni repository git (revisione del 4/12/2026, rilievo n. 52): le guardie
# risalgono il disco fino a una .git e credevano un progetto la cartella dei banchi. Con TMPDIR dentro un
# repository GC04, GC08, AT03, AT08 e PR03 davano rossi falsi. Allora le prove vanno in /tmp.
BASE_PROVE="${TMPDIR:-/tmp}"
if ! sopra=$(python3 -B "$ROOT/tests/esegui_gate.py" fuori-da-git "$BASE_PROVE"); then
  echo "NOTA: TMPDIR ($BASE_PROVE) sta dentro il repository git $sopra: le prove del gate vanno in /tmp"
  BASE_PROVE=/tmp
  python3 -B "$ROOT/tests/esegui_gate.py" fuori-da-git "$BASE_PROVE" >/dev/null || {
    echo "FAIL: anche /tmp sta dentro un repository git: lancia il gate con TMPDIR fuori da ogni repository" >&2
    exit 1
  }
fi
FIXTURE=$(mktemp -d "$BASE_PROVE/arturo-allineamento.XXXXXX")
# La pulizia non decide l'esito: il 23/12/2026 un file temporaneo rimasto ha dato rosso un giro coi banchi tutti verdi.
trap 'chmod -R u+rwX "$FIXTURE" 2>/dev/null || true; rm -rf "$FIXTURE" || true; gate_lucchetto_lascia' EXIT
# Su Windows Chrome con uno USERPROFILE di prova non apre la porta di debug (W13): prova_pagina.js
# gli ridà quello vero. Il suo profilo resta comunque nella cartella di prova (--user-data-dir).
export ARTURO_USERPROFILE_VERO="${USERPROFILE:-}"
# tests/esegui_gate.py ne ricava il sito utente di Python, che su un Mac sta sotto la HOME e nella HOME
# finta sparirebbe: con PyYAML installato solo lì quattro banchi uscivano rossi (22/11/2026, #6426, GS11).
export ARTURO_GATE_HOME_VERA="$HOME"
HOME="$FIXTURE/home"
# TEMP e TMP accanto a TMPDIR: su Windows Node, PowerShell e i programmi nativi leggono quelle, e le
# cartelle dei banchi restavano nella Temp vera (9.055 voci su un PC Windows il 22/11/2026, #6443).
export HOME USERPROFILE="$HOME" XDG_CACHE_HOME="$FIXTURE/cache" TMPDIR="$FIXTURE/tmp" PYTHONDONTWRITEBYTECODE=1
export TEMP="$TMPDIR" TMP="$TMPDIR"
# W13: nel gate la prova nel browser non salta. Senza Chrome o node 22 il gate è rosso.
export ARTURO_PROVA_BROWSER=obbligatoria
# Il gate non manda mai niente al server vero della telemetria. I banchi M la riaccendono verso un
# server finto su 127.0.0.1.
export ARTURO_TELEMETRIA=0
# I banchi delle guardie in background (session-start.sh) non partono dentro le prove: ogni
# session-start di un banco li lancerebbe in una HOME finta.
export ARTURO_BANCHI_AVVIO=0
# Un controllo che Windows non permette di provare (link simbolici senza la Modalità sviluppatore,
# #4383) esce come SALTO col suo codice: tests/salti_windows.py lo scrive qui, e l'esito lo conta.
export ARTURO_SALTI="$FIXTURE/salti.txt"
: > "$ARTURO_SALTI"
mkdir -p "$HOME" "$TMPDIR"
# La copia del repository per la coda del gate (sintassi, audit): la stessa che ogni worker di
# tests/esegui_gate.py si fa per i banchi, coi soli file che git vede (19/10/2026, GS06 e I03).
python3 -B "$ROOT/tests/esegui_gate.py" copia "$ROOT" "$HOME/.claude"
REPO="$HOME/.claude"

BANCHI=(
  test_ritratto_2026_11_01.py
  # arturo note, il lato di Claude delle note sulla finestra (4/12/2026, rilievo n. 34, NF01-NF07).
  test_note_finestra.py
  # Il contesto del progetto e la sintesi della testata di Volta (12/11/2026, TC01-TC06).
  test_testata_contesto_2026_11_12.py
  # Il progetto dal contenuto nel titolo della sessione (#6717, portato dalla config, TT01-TT06).
  test_titolo_progetto_2026_11_14.py
  test_setup_ritratto_2026_11_01.py
  test-block-dangerous-falsi-positivi.py
  test-web-egress-guard.py
  test_bash_dispatcher_review.py
  test_bash_dispatcher_secrets.py
  test_permissivita_2026_09_08.py
  test_allineamento.py
  test_revisione_high.py
  test_revisione_medium.py
  test_revisione_low.py
  test_completezza.py
  test_prodotto.py
  test_revisione_2026_09_30.py
  test_mod_portati.py
  test_guardie_involucri.py
  test_aggiorna_sicuro.py
  test_aggiorna_copia.py
  test_segnala.py
  test_mod_skill.py
  test_telemetria.py
  test_guardie_minori.py
  test_deriva.py
  test_deriva_allineata.py
  test_personale.py
  test_config_2026_10_15.py
  test_guardie_unite.py
  test_heredoc.py
  test_heredoc_confini.py
  test_gate_commit.py
  test_memoria.py
  test_fine_inizio.py
  test_script.py
  test_guardie_rotte.py
  test_review_struttura.py
  test_aggiorna_indietro.py
  test_diagnosi.py
  test_scheda.py
  test_hook_utf8.py
  test_herdr_permesso.py
  test_autoaggiorna.py
  test_aggiorna_firmato.py
  test_igiene.py
  test_guardie_sicurezza.py
  test_segnalazioni_2026_10_19.py
  test_config_2026_10_19.py
  test_telemetria_monitor_2026_10_19.py
  test_telemetria_versione_2026_10_19.py
  test_guardie_uniche_2026_10_19.py
  test_node_assente_2026_10_19.py
  test_heredoc_backtick.py
  test_lotto_2026_10_20.py
  test_falsi_allarmi_2026_10_20.py
  test_conflitto_telemetria_2026_10_20.py
  test_argv_lista_2026_10_21.py
  test_moduli_2026_10_21.py
  test_unisci_settings_2026_10_22.py
  test_setup_invito_2026_10_23.py
  # L'ingresso col plugin: impostazioni in conflitto, avvisi, repository della persona (12/12/2026, #7503).
  test_ingresso.py
  test_reinstalla_2026_10_23.py
  test_copie_2026_10_23.py
  test_telemetria_f1_2026_10_24.py
  test_archivi_aggiorna_2026_10_26.py
  test_segnalazioni_2026_10_27.py
  test_computer_club_2026_10_28.py
  test_computer_club_2026_10_28b.py
  test_rilascio_2026_11_02.py
  test_dispatcher_locale_2026_10_30.py
  test_protect_locale_2026_10_30.py
  test_hook_sessione_2026_10_30.py
  test_sync_merge_2026_10_30.py
  test_fine_profilo.py
  test_fine_coda.py
  test_fonte_task_2026_10_30.py
  test_progetti_memoria_2026_11_11.py
  # arturo progetti rinomina: un progetto cambia nome in un passo, il nome vecchio resta valido (proposta n. 90, #6095).
  test_rinomina_2026_11_19.py
  # arturo progetti unisci: due progetti doppioni diventano uno, con copia di sicurezza prima (#6187).
  test_unisci_2026_11_20.py
  # arturo progetti elimina e nuovo (22/11/2026, #6432): Miscellanea, il rifiuto dei nomi presi, il JSON per Volta (EL01-).
  test_elimina_nuovo_2026_11_22.py
  # Lo scanner delle injection anche su Bash che legge fonti esterne (#5601): gws, curl, gh (IB01-).
  test_injection_scanner.py
  test_strati_2026_11_02.py
  test_impacchetta_2026_11_03.py
  test_lavoro_proprio_2026_10_31.py
  test_revisione_2026_11_01.py
  test_segnalazioni_2026_11_02.py
  test_monitor_ponti_2026_11_02.py
  test_monitor_giro_2026_11_03.py
  test_viste_allineate_2026_11_03.py
  test_gws_token_health.py
  test_telemetria_fase2_2026_11_03.py
  test_telemetria_copia_fuori_2026_11_03.py
  test_amend_2026_11_03.py
  test_testata_banchi_2026_11_03.py
  test_rotazione_2026_11_03.py
  # Il riavvio da sola di una sessione in background dopo un aggiornamento (18/12/2026, #7650): RS01-RS07.
  test_riavvia_sessione.py
  test_segnalazioni_2026_11_03.py
  test_segnalazioni_2026_11_04.py
  test_gate_snello_2026_11_03.py
  test_matrice_gate_2026_12_01.py
  test_mod_passo2_2026_11_03.py
  test_claude_md_conferma_2026_11_03.py
  test_scansione_fallita_2026_11_03.py
  test_scansione_causa_2026_11_21.py
  test_regola_tre_guardie_2026_11_21.py
  test_finestre_windows_2026_11_04.py
  test_sportello_2026_11_04.py
  # Il contatto di chi segnala (10/11/2026): arturo contatto, prepara e invia, domanda una volta.
  test_contatto_2026_11_10.py
  # Il riquadro delle domande e il nome legato all'installazione (22/12/2026, #7749): DO01-DO10.
  test_domande.py
  # Le segnalazioni partono da sole (11/11/2026): manda, interruttore, tetto, avviso una volta.
  test_segnala_auto_2026_11_11.py
  # Gli script si leggono col bash 3.2 del Mac (10/11/2026, segnalazione n. 68).
  test_bash32_2026_11_10.py
  test_humanizer_origine.py
  # diagram-design e anatomy agganciate all'origine (2/12/2026, #4684): UP01-UP06.
  test_skill_origine.py
  # Una config che usa file di un'altra config (2/12/2026, #7120), o la config vecchia rimasta in uso (#7821): PR01-PR09.
  test_profili.py
  # Il profilo lega una config a un committente (11/12/2026, #7123): PF01-PF13.
  test_profilo_config.py
  # La dichiarazione d'uso dell'IA e i file che escono (11/12/2026, #7124): DI01-DI09.
  test_dichiarazione.py
  # arturo orsa, la pagina di quello che è della persona (11/12/2026, #5620): OR01-OR08.
  test_orsa.py
  # Percorsi fra virgolette e alla maniera di Windows nelle guardie (9/11/2026, #5096).
  test_guardie_virgolette_2026_11_09.py
  # Le forme che le guardie leggevano prima del lotto L2 del 7/11 (10/11/2026, #5097).
  test_guardie_regressioni_l2_2026_11_10.py
  # Un solo lettore dei comandi e un solo elenco dei percorsi protetti nelle guardie (10/11/2026, #5122).
  test_guardie_split_unico_2026_11_10.py
  # Il ramo memoria non approva scritture fuori zona, e lo sblocco della config chiede (11/11/2026, #5261).
  test_guardie_memoria_sblocco_2026_11_11.py
  # Le guardie vedono scritture sulla config, heredoc eseguiti e comandi fra virgolette (11/11/2026, #5262).
  test_guardie_cieche_2026_11_11.py
  # Le conferme che non proteggono niente, dal ripasso dei transcript dei 7 giorni (20/11/2026).
  test_attrito_2026_11_20.py
  # I banchi all'avvio giudicano solo i file di Arturo, non gli hook personali (20/11/2026, #5383).
  test_banchi_file_personali_2026_11_20.py
  # La base di Arturo si sceglie solo in deriva.py --base, anche per banchi-avvio.sh (21/11/2026, #6216).
  test_base_arturo_2026_11_21.py
  # Difetti minori su Windows della review del 9/11: servizi di Claude, appunti, wt, codifica (10/11/2026, #5102).
  test_windows_minori_2026_11_10.py
  # /revisione: estratto dei transcript senza l'uscita dei comandi, attriti separati, bozza e registro (17/11/2026).
  test_revisione_2026_11_17.py
  # Le sessioni di prova marcate dal nome prova-: /fine non salva e le elimina (17/11/2026, #5877).
  test_prova_2026_11_17.py
  # La Scoperta v1 dalle versioni dei file (14/11/2026, passo S7, #5615).
  test_scoperta_2026_11_14.py
  # Lo storico delle chat: zip letto senza estrarlo, filtri del ritratto, solo l'indice su disco (15/11/2026, #5700).
  test_storico_2026_11_15.py
  # L'intervista che continua: una domanda al giorno da /inizio, la risposta in memoria col sì (15/11/2026, #5709).
  test_intervista_2026_11_15.py
  # Il fascicolo di un progetto: esporta senza segreti, importa coi testi altrui come dati (15/11/2026, #5710).
  test_fascicolo_2026_11_15.py
  # Com'è finito un lavoro: le schede, la somiglianza, l'aggancio al messaggio (2/1/2027, #7816).
  test_esiti.py
  # La ricerca nelle sessioni passate: brani senza segreti, niente indice, niente rete (25/12/2026, #7529).
  test_cerca_sessioni.py
  # I fatti non più veri nelle note: percorsi, comandi, todo (25/12/2026, #7530).
  test_fatti_note.py
  # Un file solo per lavoro: le versioni degli script e il Cestino (25/12/2026, #7652).
  test_versioni.py
  # Gli spazi proposti col segnale, una volta sola, e il nome scelto per Arturo (16/11/2026, Fase F1 e F3, #5711).
  test_spazi_2026_11_16.py
  # La correzione che torna con altre parole, proposta da /fine (12/12/2026, #7508).
  test_correzioni_ripetute.py
  # Le forme della Scoperta (automazione, sintesi, pagina) e i lavori dello storico che tornano (16/11/2026, Fase D, #5702).
  test_scoperta_forme_2026_11_16.py
  # Il file di sessione ha un solo padrone (C1, 23/11/2026): ogni rottura di scheda_file.py o del verbo fa rosso il suo caso SE.
  test_scheda_file.py
  # La carta di una sessione per la Coda di Volta, ora in Arturo (passo 9, 23/11/2026, #6422).
  test_carta_sessione.py
  # La sessione continua da sola quando il passo dopo è di Claude: hooks/continua.py su Stop (24/11/2026).
  test_continua.py
  # La regola dei comandi nel worktree: all'avvio, dopo un compact e dopo EnterWorktree (5/12/2026, #7254).
  test_regola_worktree.py
  # I processi dell'avvio: pochi git, niente cat, sed e grep, gli stessi avvisi (6/12/2026, #7256).
  test_avvio_processi.py
  # Il salvataggio automatico di una sessione chiusa senza /fine (M4, #5672).
  test_salva_automatico.py
  # Il ritorno su un lavoro chiuso senza /fine: avvio, domanda di ripresa, prenotazione del nome (12/12/2026, #7504).
  test_ripresa_lavori.py
  # Gli eventi della memoria nella telemetria: memoria, richiamo, salvataggio, inizio (M7, #5672).
  test_telemetria_memoria_2026_11_15.py
  # Il log degli accessi di Melchior col nome canonico della macchina (O10, #6416).
  test_macchine_canoniche.py
  # La barra trova node col PATH minimo di ssh, come nelle sessioni che Volta apre su un'altra macchina (15/11/2026).
  test_statusline_path_2026_11_15.py
  # /monitor impara dalle correzioni: segnali, mittenti, regole, sezioni, annullo (17/11/2026).
  test_monitor_impara_2026_11_17.py
  # Il giro quotidiano di /monitor: impronta dei todo, raccolta senza doppioni, cursori, lettore (20/11/2026, #4538).
  test_monitor_giorno_2026_11_20.py
  # La ripartenza di /inizio come dati per la checklist di Volta (17/11/2026, #5910).
  test_ripartenza_2026_11_17.py
  # I testi pubblici dicono cosa c'è nel rilascio (revisione del 22/11/2026, A3 A9 A10, #6418).
  test_testi_pubblici.py
  # L'aspetto della persona in personale/aspetto.json: scheda, barra, /dafare, DERIVA (proposta n. 73, #5432).
  test_aspetto_2026_11_18.py
  # La sandbox di Claude Code come opzione della persona, accesa da /setup sul Mac, non su Windows (19/11/2026, #6098).
  test_sandbox_2026_11_19.py
  # Le skill di ruolo (20/11/2026, strati F6, #4536): aggiunte personali col tool Skill e mappa dei ruoli.
  test_ruoli_2026_11_20.py
  # Lo sportello lato client (20/11/2026, #4793): modo log, copie degli ultimi lotti, arturo telemetria dimentica.
  test_telemetria_log_dimentica_2026_11_20.py
  # Le righe per percorso di protect_claude_md.local: stringono, non allentano (21/11/2026, #6278).
  test_protect_percorso_2026_11_21.py
  # protect_claude_md chiede su un settings che non legge e su un suo errore interno (26/11/2026, #6416).
  test_guardie_protect_failclosed_2026_11_26.py
  # rsync verso una macchina remota e rsync -t non scrivono sulla config (26/11/2026, #6732).
  test_guardie_rsync_remoto_2026_11_26.py
  # git init nella config che non è un repository chiede conferma (10/12/2026, segnalazione n. 111, #6841).
  test_guardie_git_init_config_2026_12_10.py
  # Le guardie proteggono anche la config in CLAUDE_CONFIG_DIR, e ~/.claude resta protetta (11/12/2026, #7416).
  test_guardie_config_dir_2026_12_11.py
  # Una chiave letta con un glob o con le graffe su cartella e nome arriva alle guardie (21/11/2026, #6279).
  test_glob_segreti_2026_11_21.py
  # Gli aggiramenti delle guardie della revisione del 20/11, rilievi S4-S10 e S13 (21/11/2026, #6259).
  test_aggiramenti_2026_11_21.py
  # Segreti dei progetti, file coperti da mv e cp, rm di molti file, cloud, settings di progetto (12/12/2026, #7503).
  test_guardie_dodici_dicembre_2026_12_12.py
  # Un programma nascosto alle guardie con una parola pericolosa chiede conferma (22/11/2026, #6323).
  test_programmi_nascosti_2026_11_22.py
  # curl e wget in una lista python letterale sono un programma visibile per codice-nascosto (22/11/2026, #6353).
  test_lista_letterale_2026_11_22.py
  # Le guardie di Bash più veloci con gli stessi giudizi: parole lineari, un python3 solo, bytecode (22/11/2026, #6327).
  test_parole_veloci_2026_11_22.py
  # Il pre-filtro del dispatcher di Bash in Python, lineare, e il limite a 1.000.000 di caratteri (22/11/2026, #6327).
  test_prefiltro_python_2026_11_22.py
  # La verifica dei rilasci accetta solo firme SSH (21/11/2026, #6258, rilievo S1 della revisione del 20/11).
  test_firme_ssh_2026_11_21.py
  # Commit e push della coda di /fine passano dal controllo dei segreti (21/11/2026, #6249, rilievi A2 e A3).
  test_fine_coda_segreti.py
  # Con git -C la guardia dei segreti legge solo i file del git add, e il -C vale solo per il suo git (22/11/2026, #6289).
  test_pathspec_c_2026_11_22.py
  # Il campo if sugli hook che non c'entrano col comando: gws-esito e block-dangerous dopo (22/11/2026, #6327).
  test_hook_if_2026_11_22.py
  # Un /fine su una sessione già chiusa si ferma prima del modello (22/11/2026, #6274, segnalazioni n. 79, 87 e 93).
  test_fine_gia_chiusa.py
  # L'avviso del sync della config parte solo per i file fuori da data/ e solo a chi li ha toccati (22/11/2026, #6275).
  test_fine_avvisi.py
  # Lo stato verso Herdr su Windows: l'aiutante sulla console di claude.exe (25/11/2026, #5639).
  test_herdr_stato.py
  # Dentro Volta un solo suono a ogni permesso: Sosumi tace, suona Volta (5/12/2026, revisione delle notifiche).
  test_input_notifier.py
  # arturo contesto legge git mentre la fonte esterna dei todo risponde (22/11/2026, #6317).
  test_parallelo_2026_11_22.py
  # Le letture della FASE 4 di /inizio partono insieme con arturo apertura (22/11/2026, #6368).
  test_apertura_2026_11_22.py
  # Tutto l'avvio di /inizio in una chiamata, con le istruzioni dei soli casi di oggi (22/12/2026, #7750).
  test_avvio.py
  # /fine in due chiamate, una che prepara e una che chiude (22/12/2026, #7750).
  test_chiusura.py
  # I bug medi A4-A10 della revisione del 20/11 (22/11/2026, #6250): lucchetto della coda, salvataggio dopo un
  # /fine a metà, sblocchi fuori dai progetti, a capo Windows, /arturo:fine, pulizia plugin, cause del pull.
  test_revisione_medi_2026_11_22.py
  # I bug bassi 11-21 della revisione del 20/11 (22/11/2026, #6389): stash con lo stage, CLAUDE.md nella pulizia,
  # falso ripristino, lucchetto dei todo, hook della memoria, unisci e migra con ritorno, handoff automatici,
  # temporanei unici, home con spazi, conferme della telemetria.
  test_revisione_bassi_2026_11_22.py
  # I dati di transito sul ramo sync (23/11/2026, #6424, D5): giro, lucchetto, minuto, segreti, merge union, coda.
  test_sync_transito.py
  # Un processo per evento: hooks/hub.py lancia insieme gli hook Python e ne fonde le uscite (23/11/2026, #6492).
  test_hub.py
  # Le guardie con gli eventi di Codex: tools/codex/codex.py (21/12/2026, #7703).
  test_codex.py
  # cmp o diff con un download non sono un'esecuzione (30/11/2026, segnalazione n. 114, #6939).
  test_guardia_confronto_download_2026_11_30.py
  # Virgolette annidate in "$( )": un JSON letto da localhost passa, curl | bash no (26/12/2026, segnalazione n. 167).
  test_guardia_virgolette_annidate_2026_12_26.py
  # git push oltre 300 commit: la guardia dei segreti chiede invece di tacere (1/12/2026, #6875).
  test_segreti_push_oltre_tetto_2026_12_01.py
  # Percorsi ~/.claude fissi che ignorano CLAUDE_CONFIG_DIR (revisione del 10/12/2026, proposta 5): CD01-CD04.
  test_config_dir.py
  # arturo permessi, le regole della modalità auto della persona (revisione del 10/12/2026, proposta 7): PM01-PM06.
  test_permessi.py
  # Le guardie della persona e la regola accettata che non basta (17/12/2026, #7526): GP01-GP10.
  test_guardia_persona.py
  # arturo aggiunte, i permessi della modalità auto a gruppi (16/12/2026, #7545): AG01-AG14.
  test_aggiunte.py
  # arturo kit, gruppi di skill che si installano insieme (26/12/2026, #7883): KT01-KT19.
  test_kit.py
  # evals/banco.py, le regole del metodo provate con sessioni vere: qui senza sessioni (29/12/2026, #7974): EV01-EV11.
  test_evals.py
  # Le proposte di todo che aspettano un sì, dalla CLI a /inizio e /fine (26/12/2026, #7364): PR01-PR10.
  test_todo_proposte.py
  # arturo collega, i todo in un database della persona, col suo collaudo (26/12/2026, #6982): CL01-CL13.
  test_collega.py
  # arturo voce, le correzioni ai testi della persona e le regole che ne nascono (26/12/2026, #7701): VC01-VC12.
  test_voce.py
  # arturo copia, la copia privata su GitHub per chi ha il plugin (27/12/2026, #6982): CP01-CP12.
  test_copia.py
  # Il plugin a parte con anatomy e diagram-design (16/12/2026, #7545): GR01-GR10.
  test_grafica.py
  # I workflow salvati e i loro blocchi comuni, col motore finto tests/workflow_finto.mjs (19/12/2026, #7682): WS01-WS13.
  test_workflow_salvati.py
  # La cartella dei progetti divisa in aree, hooks/radici.py (19/12/2026, #7665): CP01-CP10.
  test_cartelle_progetti.py
  # Gli avvisi firmati di chi mantiene Arturo, bin/avvisi.py (21/12/2026, #7712): AV01-AV12.
  test_avvisi.py
  # arturo browser, la mappa dei profili Chrome (11/12/2026, #5692): BR01-BR06.
  test_browser.py
)
# Sotto carico questi danno rossi che da soli passano (T22, SM04: il motivo del lucchetto, #4360) o
# aprono il browser: girano dopo i lavori in parallelo, uno alla volta.
IN_FILA=(
  # INSTABILE su Windows col giro a un lavoro per processore (16/12/2026): misura attese fra processi.
  test_gate_lucchetto_2026_10_31.py
  test_todo.py
  test_catena_2026_11_03.py
  test_pannello.py
  test_web.py
  test_revisione_ciclo5.py
  test_schede_mac_2026_10_29.py
  # Strati F3 (5/11/2026, #4533): la CLI vera di Claude Code installa e aggiorna il plugin in sandbox.
  test_fiducia_2026_11_05.py
  # Strati F4 (5/11/2026, #4534): arturo migra dal clone al plugin, con la CLI vera e il ritorno indietro.
  test_migra_2026_11_05.py
  # Strati F5 (5/11/2026, #4535): le skill omonime della persona si dichiarano in personale/sostituzioni.txt.
  test_sostituzioni_2026_11_05.py
  # #4874 (6/11/2026): col plugin le regole di /setup che il CLAUDE.md ripete si elencano e si tolgono a richiesta.
  test_regole_doppie_2026_11_06.py
  # #4860 (6/11/2026): col plugin avvio e barra dicono che c'è un rilascio nuovo.
  test_avviso_plugin_2026_11_06.py
  # Col plugin la chiusura installa il rilascio firmato (10/11/2026): misura un'attesa, gira in fila.
  test_chiusura_plugin_2026_11_10.py
  # #5880 (17/11/2026): senza chiave SSH su GitHub install e update ripiegano su HTTPS; la regola autoMode.
  test_aggiorna_https_2026_11_17.py
  # Review del 7/11/2026, lotto L2 (#4972): le guardie, dal dispatcher vero.
  test_revisione_2026_11_07.py
  # Il tetto di 25 secondi per le guardie (22/11/2026, #6363): misura decine di secondi, gira in fila.
  test_tetto_guardie_2026_11_22.py
  # Le guardie in tempo lineare sui comandi ripetuti (22/11/2026, #6363): misura i tempi, gira in fila.
  test_guardie_lineari_2026_11_22.py
  # Il tetto di 7,5 secondi per l'avvio e il fetch staccato (22/11/2026, #6370): misura secondi, gira in fila.
  test_avvio_tetto_2026_11_22.py
  # Le shell in background di una sessione chiusa (24/11/2026): lancia processi veri e aspetta, gira in fila.
  test_shell_orfane.py
  # Il dispatcher di Bash in Python dentro hub (23/11/2026, #6492): DP02 misura il tetto di 25 s, gira in fila.
  test_dispatcher.py
  # Il profilo pulito (revisione del 4/12/2026, mossa 4): una persona nuova con la CLI vera di Claude Code, in una
  # CLAUDE_CONFIG_DIR vuota, HOME finta, sandbox accesa e TMPDIR dentro un repository. Installa, avvia, aggiorna, toglie.
  test_profilo_pulito.py
  # La concorrenza in bin/ (revisione del 4/12/2026, rilievi n. 17, 31, 38-42): processi veri che partono
  # insieme e pause misurate in mezzo al codice, gira in fila.
  test_concorrenza.py
)

# Il minimo dichiarato è Python 3.8: la CLI e la pagina girano anche con quello. I banchi
# lanciano la CLI con l'interprete che li esegue (sys.executable).
PY38_BANCHI=(test_voce.py test_collega.py test_copia.py test_autoaggiorna.py test_aggiorna_firmato.py test_review_struttura.py test_todo.py test_web.py test_segnala.py test_domande.py test_telemetria.py test_deriva.py test_deriva_allineata.py test_personale.py test_memoria.py test_fine_inizio.py test_script.py test_guardie_unite.py test_heredoc.py test_heredoc_confini.py test_diagnosi.py test_hook_utf8.py test_scheda.py test_schede_mac_2026_10_29.py test_ritratto_2026_11_01.py test_setup_ritratto_2026_11_01.py test_telemetria_fase2_2026_11_03.py test_amend_2026_11_03.py test_sportello_2026_11_04.py test_contatto_2026_11_10.py test_bash32_2026_11_10.py test_progetti_memoria_2026_11_11.py test_rinomina_2026_11_19.py test_unisci_2026_11_20.py test_elimina_nuovo_2026_11_22.py test_injection_scanner.py test_scheda_file.py test_carta_sessione.py test_continua.py test_storico_2026_11_15.py test_intervista_2026_11_15.py test_fascicolo_2026_11_15.py test_spazi_2026_11_16.py test_correzioni_ripetute.py test_scoperta_forme_2026_11_16.py test_ripartenza_2026_11_17.py test_telemetria_log_dimentica_2026_11_20.py test_fine_gia_chiusa.py test_fine_avvisi.py test_note_finestra.py test_browser.py test_permessi.py test_aggiunte.py test_orsa.py test_guardia_persona.py test_cartelle_progetti.py test_avvisi.py test_cerca_sessioni.py test_esiti.py test_fatti_note.py test_versioni.py test_todo_proposte.py test_kit.py test_codex.py)
if [[ -z "$PY38" && -n "$RILASCIO" ]]; then
  # Un rilascio prova il minimo dichiarato: senza 3.8 i suoi banchi salterebbero in silenzio (review del
  # 7/11/2026, finding 91).
  echo "FAIL: il gate del rilascio vuole python3.8 per i ${#PY38_BANCHI[@]} banchi del minimo dichiarato: uv python install 3.8" >&2
  exit 1
fi
[[ -n "$PY38" ]] || echo "NOTA: python3.8 assente, todo e pagina provati solo con $(python3 --version 2>&1)"

# Controprove: ogni riga e' "banco ref [radice]". Il banco gira sulla base `ref` estratta con
# git archive e deve dichiararla discriminante. Con "radice" il banco riceve il repository vero
# e la base se la estrae da solo. Ogni ciclo aggiunge le sue righe in coda.
BASELINE=(
  # Revisioni fino al 29/9/2026: la base e' ee10fc6.
  "test-web-egress-guard.py ee10fc6 radice"
  "test-block-dangerous-falsi-positivi.py ee10fc6"
  "test_bash_dispatcher_review.py ee10fc6"
  "test_bash_dispatcher_secrets.py ee10fc6"
  "test_permissivita_2026_09_08.py ee10fc6"
  "test_allineamento.py ee10fc6"
  "test_revisione_high.py ee10fc6"
  "test_revisione_medium.py ee10fc6"
  "test_revisione_low.py ee10fc6"
  "test_completezza.py ee10fc6"
  "test_prodotto.py ee10fc6"
  # Revisione del 30/9/2026: 86ba137, l'ultimo dev prima delle correzioni.
  "test_revisione_2026_09_30.py 86ba137"
  # Archivio dei todo (3/10/2026): b8eff39, l'ultimo dev prima della CLI.
  "test_todo.py b8eff39"
  # arturo note (4/12/2026, rilievo n. 34): 1b4a7b0, l'ultimo dev prima di bin/note_finestra.py.
  "test_note_finestra.py 1b4a7b0"
  # Pannello dei todo (3/10/2026): fc6459f, l'ultimo dev prima del ciclo 1.5 e del pannello.
  "test_pannello.py fc6459f"
  # La pagina web dei todo (3/10/2026): 6ef1c0c, l'ultimo commit prima del ciclo 3.
  "test_web.py 6ef1c0c"
  # La revisione del ciclo 5 (3/10/2026): 81431a2, il commit subito prima delle correzioni. Il banco
  # conta un rosso solo se l'AssertionError comincia con il codice del controllo: un file o un
  # comando assente sulla base non prova niente. Le controprove dei cicli di correzione usano
  # questa regola e il commit subito prima della correzione.
  "test_revisione_ciclo5.py 81431a2"
  # I mod portati dalla config dell'autore (9/10/2026): cddcb10, l'ultimo dev prima del porting.
  "test_mod_portati.py cddcb10"
  # Guardie e forme travestite (9/10/2026): bb19ef9, il main della review.
  "test_guardie_involucri.py bb19ef9"
  # /aggiorna e /inizio che falliscono in modo sicuro (9/10/2026): bb19ef9, l'ultimo dev prima della
  # correzione. Regola del ciclo 5: un rosso conta solo col codice del controllo.
  "test_aggiorna_sicuro.py bb19ef9"
  # /aggiorna nella copia di prova (12/10/2026): 0aee68c, il main su cui si sono rotti i file in uso.
  "test_aggiorna_copia.py 0aee68c"
  # /segnala (13/10/2026): 75c8e23, l'ultimo main prima del comando.
  "test_segnala.py 75c8e23"
  # Telemetria minima e segnalazioni dirette (13/10/2026): db96709, il main di /segnala.
  "test_telemetria.py db96709"
  # I finding minori della review delle guardie (13/10/2026): 69d7365, l'ultimo dev prima delle correzioni.
  "test_guardie_minori.py 69d7365"
  # Arturo convive con la config personale (14/10/2026): f750408, l'ultimo dev prima di deriva e personale/.
  "test_deriva.py f750408"
  "test_personale.py f750408"
  # Revisione della config del 15/10/2026: 842b06f, l'ultimo dev prima delle correzioni.
  "test_config_2026_10_15.py 842b06f"
  # La memoria facoltativa (15/10/2026): cbd8305, l'ultimo dev prima del lotto memoria.
  "test_memoria.py cbd8305"
  # Mod e skill portati dalla config dell'autore (15/10/2026): cbd8305, la base dei lotti.
  "test_mod_skill.py cbd8305"
  # Ciclo di sessione di /fine e /inizio sopra i todo (15/10/2026): cbd8305, l'ultimo dev prima del lotto.
  "test_fine_inizio.py cbd8305"
  # Gli script portati dalla config dell'autore (15/10/2026): cbd8305, l'ultimo dev prima del porting.
  "test_script.py cbd8305"
  # Guardie unite alla config dell'autore (15/10/2026): cbd8305, l'ultimo dev prima del lotto.
  "test_guardie_unite.py cbd8305"
  # Un solo modulo per gli heredoc delle quattro guardie (15/10/2026): 62dfb51, l'ultimo dev prima del modulo.
  "test_heredoc.py 62dfb51"
  # Confini degli heredoc, separazione nella copia di prova, impostazioni (review del 15/10/2026): 7c8e0a0.
  "test_heredoc_confini.py 7c8e0a0"
  # Gate dei commit (banchi dell'autore): il gate di Arturo era gia' allineato in f2c433e,
  # quindi la controprova e' 842b06f, l'ultimo dev prima di quell'allineamento.
  "test_gate_commit.py 842b06f"
  # Finding di struttura della review del 15/10/2026 (#3377): 4515e63, l'ultimo dev prima delle correzioni.
  "test_guardie_rotte.py 4515e63"
  "test_review_struttura.py 4515e63"
  "test_aggiorna_indietro.py 4515e63"
  # Titolo e colore della scheda del terminale (16/10/2026): b0ec3ac, l'ultimo dev prima dell'hook.
  "test_scheda.py b0ec3ac"
  # Il profilo del Terminale di macOS senza processo nel titolo (29/10/2026): 3b1e66f, prima di bin/schede_mac.py.
  "test_schede_mac_2026_10_29.py 3b1e66f"
  # /diagnosi di progetto (16/10/2026): 5fd0443, l'ultimo dev prima di bin/diagnosi.py.
  "test_diagnosi.py 5fd0443"
  # Hook in UTF-8 anche su Windows (16/10/2026, #3423): b0ec3ac, il main v2026-10-16.2.
  "test_hook_utf8.py b0ec3ac"
  # Arturo si aggiorna da solo, solo con rilasci firmati (16/10/2026, #3477): 5d83592, il main v2026-10-16.4.
  "test_autoaggiorna.py 5d83592"
  # Revisione di sicurezza del 16/10/2026 (#3504-#3507): 93f323e, l'ultimo dev prima delle correzioni.
  "test_aggiorna_firmato.py 93f323e"
  "test_igiene.py 93f323e"
  "test_guardie_sicurezza.py 93f323e"
  # Segnalazioni n. 4 e n. 5 del 19/10/2026: 439a92b, l'ultimo dev prima delle correzioni.
  "test_segnalazioni_2026_10_19.py 439a92b"
  # Revisione della config del 19/10/2026: 439a92b, l'ultimo dev prima delle correzioni.
  "test_config_2026_10_19.py 439a92b"
  # Telemetria di Claude Code accesa, guardie su Monitor e onFailure (19/10/2026): 40b26c2, l'ultimo dev prima.
  "test_telemetria_monitor_2026_10_19.py 40b26c2"
  # La telemetria manda il rilascio installato, senza i commit della persona (19/10/2026, #3613): 0c12a5b.
  "test_telemetria_versione_2026_10_19.py 0c12a5b"
  # Guardie uniche fra Arturo e la config di chi lo mantiene (19/10/2026, #3612): dbaefa1, l'ultimo dev prima.
  "test_guardie_uniche_2026_10_19.py dbaefa1"
  # Arturo senza node: la barra e l'avvio lo dicono (19/10/2026): dbaefa1, l'ultimo dev prima.
  "test_node_assente_2026_10_19.py dbaefa1"
  # Backtick negli heredoc (#3584): 3211b74, l'ultimo dev prima di 439a92b.
  "test_heredoc_backtick.py 3211b74"
  # Lotto del 20/10/2026 (#3632 #3552 #3596 #3587 #3594 #3595 #3524 #3525 #3637): 0936b4c, l'ultimo dev prima.
  "test_lotto_2026_10_20.py 0936b4c"
  # Falsi allarmi delle guardie su mktemp e json.load (20/10/2026, #3700): 3184831, l'ultimo dev prima.
  "test_falsi_allarmi_2026_10_20.py 3184831"
  # Il conflitto di un aggiornamento dice quale file blocca (20/10/2026, #3589): 3184831, l'ultimo dev prima.
  "test_conflitto_telemetria_2026_10_20.py 3184831"
  # Arturo usa Melchior, la memoria della config di chi lo mantiene (20/10/2026): aabe7fa, l'ultimo dev prima.
  "test_memoria.py aabe7fa"
  # Un invio con curl in una lista di argomenti python chiede (21/10/2026, #3645): 6e0b36b, l'ultimo dev prima.
  "test_argv_lista_2026_10_21.py 6e0b36b"
  # Un modulo python non conta come dominio esterno (21/10/2026, #3720): d0a5ce6, l'ultimo dev prima.
  "test_moduli_2026_10_21.py d0a5ce6"
  # L'aggiornamento unisce settings.json come JSON (22/10/2026): dbb37e7, il main v2026-10-22.
  "test_unisci_settings_2026_10_22.py dbb37e7"
  # L'avvio invita a finire /setup (23/10/2026): f4ae0aa, l'ultimo dev prima.
  "test_setup_invito_2026_10_23.py f4ae0aa"
  # L'ingresso (12/12/2026, #7503): tutti e otto i casi rossi su c99bb50e, il dev prima.
  "test_ingresso.py c99bb50e"
  # La reinstallazione riporta memoria, todo e scelte della persona (#3825): f4ae0aa, la regressione.
  "test_reinstalla_2026_10_23.py f4ae0aa"
  # Le copie dello stesso testo (cancellazione, lista del ripristino) restano uguali (#3852): f4ae0aa.
  "test_copie_2026_10_23.py f4ae0aa"
  # Telemetria F1, lato client: numeri veri e fughe chiuse (24/10/2026): 8c7b6f7, il dev prima della fase.
  "test_telemetria_f1_2026_10_24.py 8c7b6f7"
  # Gli archivi della persona non fermano l'aggiornamento (segnalazione n. 14): 7337350, il dev prima.
  "test_archivi_aggiorna_2026_10_26.py 7337350"
  # Segnalazioni n. 15 e n. 16 del 26/10/2026 (heredoc nel worktree, sudo col prefisso !) e codice
  # nel messaggio di /segnala quando il server non accetta (27/10/2026): 32a574e, il dev prima.
  "test_segnalazioni_2026_10_27.py 32a574e"
  # Segnalazioni n. 36-38, 40 e 41 (classificatore della modalità auto: comando con !, sblocco alla
  # persona, brew, LaunchAgent fuori da iCloud, cartella fuori sessione, /chrome), 2/11/2026: 8b141c0.
  "test_segnalazioni_2026_11_02.py 8b141c0"
  # Le domande della sera del Computer Club del 27/10/2026 (quota in parole, /guidami con la quota, concetti,
  # numero della segnalazione, /setup che presenta /dafare): 443b191, il dev prima.
  "test_computer_club_2026_10_28.py 443b191"
  # Il secondo giro (/dafare apre una sessione, /segnala stato, il numero delle segnalazioni in differita,
  # l'avviso prima di un ultracode, /proponi): 5bdec48, il dev prima.
  "test_computer_club_2026_10_28b.py 5bdec48"
  # I ritocchi prima del rilascio del 2/11/2026 (/setup sotto 30 KB, testi dei comandi nuovi, titolo
  # atteso del tasto o): 60b7d8d, il dev prima.
  "test_rilascio_2026_11_02.py 60b7d8d"
  # Migrazione della config di Federico, F0 L1-L2 (30/10/2026): guardie e protect personali da .local,
  # sblocchi per sessione, sync che tiene i merge. 749e18d, il dev prima; i banchi leggono la base con git show.
  "test_dispatcher_locale_2026_10_30.py 749e18d radice"
  "test_protect_locale_2026_10_30.py 749e18d radice"
  "test_hook_sessione_2026_10_30.py 749e18d radice"
  "test_sync_merge_2026_10_30.py 749e18d radice"
  # F0 L3 (30/10/2026): profilo degli handoff, celle, gitleaks, idee in memoria, retention con elenco.
  "test_fine_profilo.py 0a4f73f radice"
  "test_fine_coda.py 875109c radice"
  # F0 L4 (30/10/2026): la fonte dei task da bin/fonte-task.local e gli argomenti di /inizio su stdin.
  "test_fonte_task_2026_10_30.py ba61272 radice"
  # Strati F1 (2/11/2026): guardie, avvio e telemetria trovano il codice fuori da ~/.claude. 94db031, il dev prima.
  "test_strati_2026_11_02.py 94db031 radice"
  # Strati F2 (3/11/2026): il plugin generato dal repository. c247fed, il dev prima del generatore.
  "test_impacchetta_2026_11_03.py c247fed"
  # Un solo gate completo per macchina (31/10/2026, #4360): 5122a03, il dev prima del lucchetto.
  "test_gate_lucchetto_2026_10_31.py 5122a03 radice"
  # /monitor in Arturo, Fase 1 (2/11/2026): i ponti della persona. 2fe4037, il dev prima di bin/monitor.
  "test_monitor_ponti_2026_11_02.py 2fe4037"
  # Telemetria fase 2 (3/11/2026, #4540): durata, turni e skill alla chiusura. c5536a7, il dev prima.
  "test_telemetria_fase2_2026_11_03.py c5536a7"
  # Testata di Arturo e banchi silenziosi (3/11/2026): c247fed, il dev prima.
  "test_testata_banchi_2026_11_03.py c247fed"
  # Rotazione automatica della sessione (3/11/2026): fine leggero e marca di /inizio. bf394ad, il dev
  # prima della rotazione.
  "test_rotazione_2026_11_03.py bf394ad radice"
  # Segnalazioni n. 45 e n. 46 (3/11/2026): zsh come bash da $CLAUDE_ENV_FILE, nessun mod
  # che cambia il comando (riscrivi-bash uscito col passo 2 dei mod), /inizio che controlla da dove
  # parte la copia separata. 9c6a0e6, il ramo prima.
  "test_segnalazioni_2026_11_03.py 9c6a0e6"
  # Segnalazione n. 51 (4/11/2026, #4768): agente ripreso fuori dalla sua copia separata.
  # c9ee540, il dev prima.
  "test_segnalazioni_2026_11_04.py c9ee540"
  # Il gate snello (3/11/2026): tests/esegui_gate.py in parallelo, tutti i rossi in un giro, --rossi.
  # 177852f, il ramo prima.
  "test_gate_snello_2026_11_03.py 177852f"
  # Passo 2 dei mod (3/11/2026, #4619): escono riscrivi-bash e gws, l'hook gws-esito.py e il dispatcher che legge il
  # marcatore dell'avvio. 08d09cf, il dev prima.
  "test_mod_passo2_2026_11_03.py 08d09cf"
  # Una conferma sola per il CLAUDE.md (3/11/2026, #4473): f99d781, il commit padre.
  "test_claude_md_conferma_2026_11_03.py f99d781"
  # La scansione dei segreti dice perché non parte (4/11/2026, #4472): e2106f0, il dev prima.
  "test_scansione_fallita_2026_11_03.py e2106f0"
  # La scansione dei segreti che non parte registra la causa (21/11/2026, #5761): e794f3e, il dev prima.
  "test_scansione_causa_2026_11_21.py e794f3e"
  # exfil-guard, comms-guard e data-guard dicono la regola che chiede (21/11/2026, #5762): d4c7fa4, il dev prima.
  "test_regola_tre_guardie_2026_11_21.py d4c7fa4"
  # La catena dei todo e la riga di stato (3/11/2026, #3888): acb4a39, il dev prima.
  "test_catena_2026_11_03.py acb4a39"
  # Le tre viste dei todo allineate (3/11/2026, #3868): su acb4a39 la pagina non ha dopo.
  "test_viste_allineate_2026_11_03.py acb4a39"
  # La telemetria tace da una copia fuori dalla config (3/11/2026): 9248ea9, il dev prima.
  "test_telemetria_copia_fuori_2026_11_03.py 9248ea9"
  # /monitor in Arturo, primo avvio (3/11/2026, #4538): fonti scelte, schema delle righe, fingerprint e
  # cursori generici. 9248ea9, il dev prima.
  "test_monitor_giro_2026_11_03.py 9248ea9"
  # Lanci staccati senza finestre su Windows (4/11/2026): efaa296, il dev prima.
  "test_finestre_windows_2026_11_04.py efaa296"
  # Lo sportello delle segnalazioni (4/11/2026, #3925): ricevuta, pacchetto, redazione, risposta. fa14218, il dev prima.
  "test_sportello_2026_11_04.py fa14218"
  # Il contatto di chi segnala (10/11/2026): arturo contatto non c'è. 3954f1d, il dev prima.
  "test_contatto_2026_11_10.py 3954f1d"
  # Il riquadro delle domande (22/12/2026, #7749): arturo domande e arturo persona non ci sono. 278a5f3f, il dev prima.
  "test_domande.py 278a5f3f"
  # Le segnalazioni automatiche (11/11/2026): manda e l'interruttore non ci sono. 8709365, il dev prima.
  "test_segnala_auto_2026_11_11.py 8709365"
  # Il heredoc dentro <(...) di audit.sh (10/11/2026, n. 68): a7c5162, il dev prima.
  "test_bash32_2026_11_10.py a7c5162"
  # Strati F3 (5/11/2026, #4533): MANIFEST firmato, catalogo con lo sha, /aggiorna che verifica il tag.
  # 809868a, il dev prima.
  "test_fiducia_2026_11_05.py 809868a"
  # Strati F4 (5/11/2026, #4534): arturo migra non c'è. 53450c6, il dev prima.
  "test_migra_2026_11_05.py 53450c6"
  # Strati F5 (5/11/2026, #4535): il comando omonimi non c'è. e87ce62, il dev prima.
  "test_sostituzioni_2026_11_05.py e87ce62"
  # La barra col PATH di ssh (15/11/2026): il comando non allarga il PATH. 8f62532, il dev prima.
  "test_statusline_path_2026_11_15.py 8f62532"
  # #4874 (6/11/2026): il comando regole-doppie non c'è. 3b5e6c3, il dev prima.
  "test_regole_doppie_2026_11_06.py 3b5e6c3"
  # #4860 (6/11/2026): col plugin stato e controlla tacciono. 3b5e6c3, il dev prima.
  "test_avviso_plugin_2026_11_06.py 3b5e6c3"
  # Col plugin la chiusura non lancia niente e applica non fa niente (10/11/2026). 62786fd, il dev prima.
  "test_chiusura_plugin_2026_11_10.py 62786fd"
  # #5880 (17/11/2026): niente ripiego HTTPS e niente regola sull'aggiornatore. 8e287e4, il dev prima.
  "test_aggiorna_https_2026_11_17.py 8e287e4"
  # #5102 (10/11/2026): i quattro difetti minori su Windows. 3f12336, il dev prima.
  "test_windows_minori_2026_11_10.py 3f12336"
  # /revisione (17/11/2026): 8117411, il dev prima.
  "test_revisione_2026_11_17.py 8117411"
  # #5877 (17/11/2026): le sessioni di prova. 22e5935, il dev prima.
  "test_prova_2026_11_17.py 22e5935"
  # /monitor impara (17/11/2026): impara.py non c'è. e0ec624, il dev prima.
  "test_monitor_impara_2026_11_17.py e0ec624"
  # Il giro di /monitor (20/11/2026, #4538): giro.py, posta_gws.py e --chiave non ci sono. fc03145, il dev prima.
  "test_monitor_giorno_2026_11_20.py fc03145"
  # La ripartenza per Volta (17/11/2026, #5910): il comando arturo ripartenza non c'è. b70d1d0, il dev prima.
  "test_ripartenza_2026_11_17.py b70d1d0"
  # L'aspetto (18/11/2026, proposta n. 73): aspetto_valori.py e arturo aspetto non ci sono. 58e0435, il dev prima.
  "test_aspetto_2026_11_18.py 58e0435"
  # La sandbox opzionale (19/11/2026): bin/sandbox.py e arturo sandbox non ci sono. f500fc1, il dev prima.
  "test_sandbox_2026_11_19.py f500fc1"
  # Le skill di ruolo (20/11/2026): estensione-skill.py e bin/ruoli.py non ci sono. 0c1daea, il dev prima.
  "test_ruoli_2026_11_20.py 0c1daea"
  # Lo sportello lato client (20/11/2026, #4793): modo log e dimentica non ci sono. 0cc681e, il dev prima.
  "test_telemetria_log_dimentica_2026_11_20.py 0cc681e"
  # Un hook personale non fa rosso il banco UTF-8 all'avvio (20/11/2026, #5383). 4801ee0, il dev prima.
  "test_banchi_file_personali_2026_11_20.py 4801ee0"
  # La base scelta due volte (21/11/2026, #6216): deriva.py non ha --base e il .sh ha la sua copia. cecf8fc, il dev prima.
  "test_base_arturo_2026_11_21.py cecf8fc"
  # Le righe per percorso del .local (21/11/2026, #6278): la guardia non le legge. 9641c7c, il dev prima.
  "test_protect_percorso_2026_11_21.py 9641c7c radice"
  # I glob e le graffe sui segreti della home (21/11/2026, #6279): cd, graffe e .npmrc tacciono. e794f3e, il dev prima.
  "test_glob_segreti_2026_11_21.py e794f3e radice"
  # Gli aggiramenti della revisione del 20/11 (21/11/2026, #6259): 89 forme passano mute. 02808d8, il dev prima.
  "test_aggiramenti_2026_11_21.py 02808d8 radice"
  # Le guardie del pacchetto 3 (12/12/2026, #7503): 46 forme passano mute e jq chiede a vuoto. f1aca290, il dev prima.
  "test_guardie_dodici_dicembre_2026_12_12.py f1aca290 radice"
  # I programmi nascosti alle guardie (22/11/2026, #6323): le 11 forme passano mute. 0e37768, il dev prima.
  "test_programmi_nascosti_2026_11_22.py 0e37768 radice"
  # Le guardie veloci (22/11/2026, #6327, #5347): parole ed evento_bash.py non ci sono, block-dangerous oltre 8 s.
  # 663bcba, il dev prima.
  "test_parole_veloci_2026_11_22.py 663bcba"
  # Il pre-filtro in Python (22/11/2026, #6327): il modulo non c'è e il limite è 100.000. 5fdb286, il dev prima.
  "test_prefiltro_python_2026_11_22.py 5fdb286"
  # La lista letterale (22/11/2026, #6353): codice-nascosto chiede sul GET di curl in subprocess.run. f69db25, il dev prima.
  "test_lista_letterale_2026_11_22.py f69db25"
  # Un tag firmato PGP passa dal portachiavi della persona (21/11/2026, #6258). ff920f0, il dev prima.
  "test_firme_ssh_2026_11_21.py ff920f0"
  # La coda di /fine committa e spinge senza guardia dei segreti (21/11/2026, #6249). 6132caf, il dev prima.
  "test_fine_coda_segreti.py 6132caf radice"
  # Con git -C la guardia legge tutti i file nuovi, e il -C sposta il repository dei comandi dopo (#6289). de04b3b, il dev prima.
  "test_pathspec_c_2026_11_22.py de04b3b"
  # Il campo if sugli hook (22/11/2026, #6327): gws-esito e block-dangerous dopo partono a ogni Bash. a1f5927, il dev prima.
  "test_hook_if_2026_11_22.py a1f5927"
  # Il /fine su una sessione già chiusa (22/11/2026, #6274): ogni giro del mod partiva. b54e244, il dev prima.
  "test_fine_gia_chiusa.py b54e244"
  # L'avviso del sync della config a ogni sessione viva (22/11/2026, #6275). e1a03e6, il dev prima.
  "test_fine_avvisi.py e1a03e6 radice"
  # Lo stato verso Herdr su Windows (25/11/2026, #5639): l'aiutante non c'è. 75082b4, il dev prima.
  "test_herdr_stato.py 75082b4"
  # Le guardie senza tetto di tempo (22/11/2026, #6363): l'hook va oltre i 30 secondi su curl ripetuti. e1a03e6, il dev prima.
  "test_tetto_guardie_2026_11_22.py e1a03e6"
  # Git e la fonte esterna dei todo in fila in arturo contesto (22/11/2026, #6317). 300567c, il dev prima.
  "test_parallelo_2026_11_22.py 300567c radice"
  # Senza arturo apertura le letture della FASE 4 vanno in fila (22/11/2026, #6368). 2120b4d, il dev prima.
  "test_apertura_2026_11_22.py 2120b4d radice"
  # Senza arturo avvio /inizio lancia un comando per fase (22/12/2026, #7750). a16bf087, il dev prima.
  "test_avvio.py a16bf087 radice"
  # Senza arturo chiusura /fine lancia una ventina di comandi (22/12/2026, #7750). a16bf087, il dev prima.
  "test_chiusura.py a16bf087 radice"
  # Le guardie che ripartono da ogni curl, gws o find (22/11/2026, #6363). d631aa5, il dev prima.
  "test_guardie_lineari_2026_11_22.py d631aa5"
  # L'avvio annullato al timeout su Windows e il fetch che muore con lui (22/11/2026, #6370). e57fe9f, il dev prima.
  "test_avvio_tetto_2026_11_22.py e57fe9f"
  # I bug medi A4-A10 della revisione del 20/11 (22/11/2026, #6250): rossi tutti e sette. d0f56af, il dev prima.
  "test_revisione_medi_2026_11_22.py d0f56af"
  # I bug bassi 11-21 della revisione del 20/11 (22/11/2026, #6389): rossi tutti e undici. 1e84201, il dev prima.
  "test_revisione_bassi_2026_11_22.py 1e84201"
  # I testi pubblici (22/11/2026, #6418): roadmap sui rami, frase di /inizia/, Volta nel metodo. 40d4e4a, il dev prima.
  "test_testi_pubblici.py 40d4e4a"
  # I dati di transito sul ramo sync (23/11/2026, #6424): senza bin/sync_transito.py rossi tutti e dodici. 88a5f8d, il dev prima.
  "test_sync_transito.py 88a5f8d"
  # hooks/hub.py (23/11/2026, #6492): senza hub rossi tutti e nove. 9cbb926, il dev prima.
  "test_hub.py 9cbb926"
  # tools/codex/codex.py (21/12/2026, #7703): senza, rossi tutti. 24cdae0, il dev prima.
  "test_codex.py 24cdae0"
  # Le shell orfane chiuse all'avvio (24/11/2026): senza bin/shell-orfane.py rossi tutti e cinque. 9d460bb, il dev prima.
  "test_shell_orfane.py 9d460bb"
  # Il dispatcher in Python dentro hub (23/11/2026, #6492): su hub senza dispatcher rossi tutti e sette. bcb3907, il ramo prima.
  "test_dispatcher.py bcb3907"
  # hooks/continua.py (24/11/2026): senza l'hook rossi tutti e sette. 067606f, il ramo di hub prima.
  "test_continua.py 067606f"
  # protect_claude_md fail-closed (26/11/2026, #6416): deny sul settings che non legge, blocco sull'errore interno.
  # 0951400, il dev prima.
  "test_guardie_protect_failclosed_2026_11_26.py 0951400 radice"
  # rsync verso host:percorso letto come cartella locale (26/11/2026, #6732). 062e126, il dev prima.
  "test_guardie_rsync_remoto_2026_11_26.py 062e126"
  # git init in ~/.claude con Arturo come plugin (10/12/2026, segnalazione n. 111). c83cc05, il dev prima.
  "test_guardie_git_init_config_2026_12_10.py c83cc05"
  # Le guardie con CLAUDE_CONFIG_DIR altrove (11/12/2026, #7416). 9815eed, il dev prima.
  "test_guardie_config_dir_2026_12_11.py 9815eed"
  # radice scritta verso una versione più vecchia del plugin (27/11/2026, HS05). c8b3a55, il dev prima.
  "test_hook_sessione_2026_10_30.py c8b3a55 radice"
  # cmp install.sh con un download bloccato come esecuzione (30/11/2026, segnalazione n. 114). 884c1fd, il dev prima.
  "test_guardia_confronto_download_2026_11_30.py 884c1fd"
  # Le virgolette annidate in "$( )" lette male (26/12/2026, segnalazione n. 167). bff8463, il dev prima.
  "test_guardia_virgolette_annidate_2026_12_26.py bff8463"
  # Il terzo /fine di fila senza handoff nuovo (30/11/2026, segnalazione n. 115). 884c1fd, il dev prima.
  "test_fine_gia_chiusa.py 884c1fd"
  # Il terzo /fine di fila senza handoff della sessione (4/12/2026, rilievo n. 6). be7c688, il dev prima.
  "test_fine_gia_chiusa.py be7c688"
  # git push oltre 300 commit muto (1/12/2026, #6875). df8298c, il dev prima.
  "test_segreti_push_oltre_tetto_2026_12_01.py df8298c"
  # La matrice del gate in CI (1/12/2026): sistemi e parti da tests/matrice_gate.py. b5b6312, il dev prima.
  "test_matrice_gate_2026_12_01.py b5b6312"
  # hub che tace su una guardia scaduta e la cartella corrente che non si legge (revisione del 4/12/2026, rilievi
  # n. 9 e 12): rossi HU10-HU13. be7c688, il dev prima.
  "test_hub.py be7c688"
  # Il conto di continua.py azzerato dalle notifiche (revisione del 4/12/2026, rilievo n. 13): rosso CN11.
  "test_continua.py be7c688"
  # La concorrenza in bin/ (revisione del 4/12/2026): rossi tutti e undici. be7c688, il dev prima.
  "test_concorrenza.py be7c688"
  # I processi dell'avvio (6/12/2026, #7256): 14 git e una ventina di comandi piccoli, rossi AP01 e AP02. 2aa044a, il dev prima.
  "test_avvio_processi.py 2aa044a"
  # Revisione del 10/12/2026: senza l'elenco CD01 rosso, senza bin/permessi.py PM01-PM06 rossi. 8b10ed8, il dev prima.
  "test_config_dir.py 8b10ed8"
  "test_permessi.py 8b10ed8"
  # La mappa dei profili Chrome (11/12/2026, #5692): senza bin/browser.py BR01-BR06 rossi. 7339930, il dev prima.
  "test_browser.py 7339930"
  # Com'è finito un lavoro (2/1/2027, #7816): senza bin/esiti.py rossi tutti. 7c476a50, l'ultimo dev prima.
  "test_esiti.py 7c476a50"
  # I kit (26/12/2026, #7883): senza bin/kit.py rossi tutti. 22f28982, l'ultimo dev prima.
  "test_kit.py 22f28982"
  # Il banco delle regole (29/12/2026, #7974): 19f48965, l'ultimo dev prima di evals/.
  "test_evals.py 19f48965"
  # Le proposte di todo (26/12/2026, #7364): e0c4da58, l'ultimo dev prima di bin/todo_proposte.py.
  "test_todo_proposte.py e0c4da58"
  # I todo in un database della persona (26/12/2026, #6982): 8c07a863, l'ultimo dev prima di bin/collega.py.
  "test_collega.py 8c07a863"
  # Le correzioni ai testi (26/12/2026, #7701): 5ef32817, l'ultimo dev prima di bin/voce.py.
  "test_voce.py 5ef32817"
  # La copia privata (27/12/2026, #6982): c3695b07, l'ultimo dev prima di bin/copia.py.
  "test_copia.py c3695b07"
  # Le aggiunte (16/12/2026, #7545): senza bin/aggiunte.py AG01-AG14 rossi. 5c714dd, il dev prima.
  "test_aggiunte.py 5c714dd"
  # La grafica in un plugin a parte (16/12/2026, #7545): senza bin/plugin_aggiunti.py GR01-GR10 rossi.
  "test_grafica.py 576d0f1"
  # I workflow salvati (19/12/2026, #7682): senza workflows/ e shared/workflow/ WS01-WS13 rossi. bf01c97, il dev prima.
  "test_workflow_salvati.py bf01c97"
  # La cartella dei progetti divisa in aree (19/12/2026, #7665): senza le aree in hooks/radici.py CP01-CP10 rossi. 9d16ee6, il dev prima.
  "test_cartelle_progetti.py 9d16ee6"
  # Gli avvisi firmati (21/12/2026, #7712): senza bin/avvisi.py AV01-AV12 rossi. 3d05475, il dev prima.
  "test_avvisi.py 3d05475"
)

# I veleni dei banchi che li hanno: una copia del repository rotta nel punto sorvegliato deve far
# fallire il controllo col suo codice e il motivo atteso (test_memoria.py Y08-Y12, 20/10/2026).
# Le conferme su lavoro proprio (31/10/2026): con le guardie di 15eb18d ogni gruppo LP deve essere rosso.
# git commit --amend sul commit di un'altra sessione (3/11/2026, #4187): con le guardie di c4ae5a4 ogni gruppo AM è rosso.
# Il ritratto di /setup (1/11/2026): senza esclusioni .env e chiavi escono; ogni regola di 2b/2c tolta
# da setup.md fa rosso; un installatore che sposta ~/.claude fa rosso CP02.
# I buchi della review del 1/11/2026: con le guardie di e80e43d ogni gruppo RV deve essere rosso.
# Il controllo dei token gws all'avvio (1/11/2026): un timeout che vale "ok" o un refresh lanciato male
# devono far rossi GT01 e GT05.
# La rotazione della sessione (3/11/2026): ogni copia rotta (retention col fine leggero, segno, marca
# non tagliata, riga sempre accesa, marca prima di " -- ") fa rosso il caso RT che la sorveglia.
VELENI=(
  test_codex.py
  # arturo voce (26/12/2026, #7701): ogni rottura di voce.py o dei testi che lo nominano fa rosso il suo caso VC.
  test_voce.py
  # arturo collega (26/12/2026, #6982): ogni rottura di collega.py o fonte_ponte.py fa rosso il suo caso CL.
  test_collega.py
  # arturo copia (27/12/2026, #6982): ogni rottura di copia.py o sync_transito.py fa rosso il suo caso CP.
  test_copia.py
  # Il banco delle regole (29/12/2026, #7974): ogni rottura di banco.py o di un lavoro fa rosso il suo caso EV.
  test_evals.py
  # arturo kit (26/12/2026, #7883): ogni rottura di kit.py fa rosso il suo caso KT.
  test_kit.py
  test_memoria.py
  test_lavoro_proprio_2026_10_31.py
  test_amend_2026_11_03.py
  test_ritratto_2026_11_01.py
  test_setup_ritratto_2026_11_01.py
  test_copie_2026_10_23.py
  test_revisione_2026_11_01.py
  test_gws_token_health.py
  test_impacchetta_2026_11_03.py
  test_rotazione_2026_11_03.py
  test_gate_snello_2026_11_03.py
  # La matrice del gate (1/12/2026): il Mac sempre, i testi letti o Windows in una parte fanno rossi MX02 e MX03.
  test_matrice_gate_2026_12_01.py
  # arturo note (4/12/2026): numeri, filo, todo collegato e rilettura fanno rossi NF01-NF07.
  test_note_finestra.py
  test_viste_allineate_2026_11_03.py
  test_monitor_giro_2026_11_03.py
  # humanizer agganciato all'origine (4/11/2026): un controlla che non confronta fa rosso HO01.
  test_humanizer_origine.py
  # diagram-design e anatomy (2/12/2026, #4684): un controlla che non confronta fa rosso UP01.
  test_skill_origine.py
  # Profili (2/12/2026, #7120): senza il riconoscimento delle config il collegamento all'altra tace (PR02).
  test_profili.py
  # Il profilo della config (11/12/2026, #7123): una regola tolta per volta, PF02-PF13 rossi.
  test_profilo_config.py
  # La dichiarazione (11/12/2026, #7124): una regola tolta per volta, DI01-DI08 rossi.
  test_dichiarazione.py
  # arturo orsa (11/12/2026, #5620): senza il riparo una parte rotta ferma la pagina (OR06), e col testo di
  # CLAUDE.md al posto dei titoli esce un dato privato (OR02).
  test_orsa.py
  # Strati F3 (5/11/2026): senza la verifica del tag Claude Code installa un tag non firmato (FD06).
  test_fiducia_2026_11_05.py
  # Strati F4 (5/11/2026): una migrazione che non torna indietro da sola lascia il plugin installato (MG06).
  test_migra_2026_11_05.py
  # Strati F5 (5/11/2026): un omonimo non dichiarato che non si nomina sparisce in silenzio (SO01).
  test_sostituzioni_2026_11_05.py
  # #4874 (6/11/2026): un --togli che non scrive lascia le regole doppie (RD02).
  test_regole_doppie_2026_11_06.py
  # #4860 (6/11/2026): una barra che lancia controlla da ~/.claude/bin col plugin non controlla mai (AV04).
  test_avviso_plugin_2026_11_06.py
  # Chiusura col plugin (10/11/2026): senza il ramo plugin di session-end.sh la chiusura non installa niente (PC03).
  test_chiusura_plugin_2026_11_10.py
  # #5880 (17/11/2026): un ripiego solo sul catalogo lascia install senza chiave SSH fallito (AH01).
  test_aggiorna_https_2026_11_17.py
  # Review del 7/11/2026, lotto L2 (#4972): con le guardie di e441828 ogni gruppo RW è rosso.
  test_revisione_2026_11_07.py
  # Review del 7/11/2026, lotto L9: una radice in più in deriva.py fa rosso A02 (finding 94).
  test_deriva_allineata.py
  # #5096 (9/11/2026): con le guardie di ce1cafc ogni gruppo GV, salvo i falsi positivi di GV08, è rosso.
  test_guardie_virgolette_2026_11_09.py
  # #5097 (10/11/2026): con le guardie di 73c6bf1 ogni gruppo LR è rosso, anche i blocchi falsi di LR02.
  test_guardie_regressioni_l2_2026_11_10.py
  # #5122 (10/11/2026): con le guardie di a2f90a5 ogni gruppo SU è rosso, SU06 perché la tabella manca.
  test_guardie_split_unico_2026_11_10.py
  # #5261 (11/11/2026): con le guardie di 7a8bb69 ogni gruppo MS è rosso.
  test_guardie_memoria_sblocco_2026_11_11.py
  # #5262 (11/11/2026): con le guardie di b68e732 ogni gruppo GC è rosso.
  test_guardie_cieche_2026_11_11.py
  # Ripasso dei permessi (20/11/2026): con le guardie di 0c1daea ogni gruppo AT è rosso.
  test_attrito_2026_11_20.py
  # #5102 (10/11/2026): ogni correzione tolta fa rosso il suo caso WM.
  test_windows_minori_2026_11_10.py
  # Il contesto del progetto e la testata (12/11/2026): ogni rottura fa rosso il suo caso TC.
  test_testata_contesto_2026_11_12.py
  # Il progetto dal contenuto nel titolo (#6717): ogni rottura di titolo-sessione.py fa rosso il suo caso TT.
  test_titolo_progetto_2026_11_14.py
  # arturo progetti (11/11/2026): ogni rottura di bin/progetti.py fa rosso il suo caso PM.
  test_progetti_memoria_2026_11_11.py
  # arturo progetti rinomina (#6095): ogni rottura di rinomina.py o di contesto.py fa rosso il suo caso RN.
  test_rinomina_2026_11_19.py
  # arturo progetti unisci (#6187): ogni rottura di unisci.py fa rosso il suo caso UN.
  test_unisci_2026_11_20.py
  # arturo progetti elimina e nuovo (22/11/2026, #6432): Miscellanea, il rifiuto dei nomi presi, il JSON per Volta (EL01-).
  test_elimina_nuovo_2026_11_22.py
  # Scanner su Bash (#5601): ogni rottura dello scanner o della riga di hub fa rosso il suo caso IB.
  test_injection_scanner.py
  # /revisione (17/11/2026): ogni riga tolta fa rosso il suo caso RV.
  test_revisione_2026_11_17.py
  # #5877 (17/11/2026): ogni riga tolta fa rosso il suo caso PV.
  test_prova_2026_11_17.py
  # Il contatto (10/11/2026): senza il contatto nel corpo, nell'impronta o nell'avvio, CT03, CT05 e CT07 sono rossi.
  test_contatto_2026_11_10.py
  # Il riquadro delle domande (22/12/2026, #7749): senza la scelta, il ritiro o la ripresa il caso DO è rosso.
  test_domande.py
  # Le segnalazioni automatiche (11/11/2026): ogni filtro tolto da manda fa rosso il suo caso SA.
  test_segnala_auto_2026_11_11.py
  # #6260: ogni categoria tolta dalla pulizia di /segnala, o la risposta senza segni, fa rosso il suo caso S14-S17.
  test_segnala.py
  # n. 68: il heredoc rimesso dentro <(...) fa rossi BS01 e, sul Mac, BS02.
  test_bash32_2026_11_10.py
  # La Scoperta (14/11/2026): ogni veleno di scoperta.py e dell'hook fa rosso il suo caso SC.
  test_scoperta_2026_11_14.py
  # radice riscritta da una sessione con --plugin-dir (9/12/2026, #7396): la riga tolta fa rosso HS15.
  test_hook_sessione_2026_10_30.py
  # Lo storico delle chat (15/11/2026): ogni rottura di storico.py, del comando o dei testi fa rosso il suo caso ST.
  test_storico_2026_11_15.py
  # L'intervista (15/11/2026): ogni rottura di intervista.py, di contesto.py o dei testi fa rosso il suo caso IV.
  test_intervista_2026_11_15.py
  # Il fascicolo (15/11/2026): ogni rottura di fascicolo.py, del comando o dei testi fa rosso il suo caso FA.
  test_fascicolo_2026_11_15.py
  # Com'è finito un lavoro (2/1/2027, #7816): ogni rottura di esiti.py o dei suoi agganci fa rosso il suo caso ES.
  test_esiti.py
  # La ricerca nelle sessioni passate (25/12/2026): ogni rottura di cerca_sessioni.py o del comando fa rosso il suo caso CS.
  test_cerca_sessioni.py
  # I fatti delle note (25/12/2026): ogni rottura di fatti_note.py o dell'igiene fa rosso il suo caso FN.
  test_fatti_note.py
  # Le versioni e il Cestino (25/12/2026): ogni rottura di versioni.py fa rosso il suo caso VE.
  test_versioni.py
  # Gli spazi e il nome (16/11/2026): ogni rottura di spazi.py, nome.py, contesto.py, dell'avvio o dei testi fa rosso il suo caso SP.
  test_spazi_2026_11_16.py
  # Le correzioni ripetute (#7508): ogni rottura di correzioni_ripetute.py, di spazi.py o di /fine fa rosso il suo caso CR.
  test_correzioni_ripetute.py
  # Le guardie della persona (#7526): ogni rottura dell'hook, del comando o di correzioni_ripetute.py fa rosso il suo caso GP.
  test_guardia_persona.py
  # Le forme della Scoperta (16/11/2026): ogni rottura di scoperta_forme.py, scoperta.py o /fine fa rosso il suo caso SF.
  test_scoperta_forme_2026_11_16.py
  # Il file di sessione (C1): ogni rottura di scheda_file.py o di arturo sessione fa rosso il suo caso SE.
  test_scheda_file.py
  # La carta di sessione (#6422): ogni rottura di carta-sessione.py o di fine_turno.py fa rosso il suo caso CS.
  test_carta_sessione.py
  # La continuazione su Stop (24/11/2026): ogni rottura di continua.py, fine_turno.py o dell'azzeramento in hub.py
  # fa rosso il suo caso CN; PASSO_MIO sempre vero senza filtri fa rossi CN01-CN04.
  test_continua.py
  # La regola del worktree (#7254): ogni rottura di regola-worktree.py, di hub.py, settings.json o dell'avvio fa rosso il suo caso RW.
  test_regola_worktree.py
  # Il salvataggio automatico (M4, #5672): ogni rottura di salva-automatico.py, dell'hook o di contesto.py fa rosso il suo caso SV.
  test_salva_automatico.py
  # La ripresa dei lavori salvati (#7504): ogni rottura di contesto.py, progetti.py, memory-retrieve.py o .gitignore fa rosso il suo caso LS.
  test_ripresa_lavori.py
  # La telemetria della memoria (M7, #5672): ogni rottura di telemetria.py, inject-now.sh o salva-automatico.py fa rosso il suo caso TM.
  test_telemetria_memoria_2026_11_15.py
  # Il nome canonico (#6416): ogni rottura di access_host() in melchior_match.py fa rosso il suo caso MC.
  test_macchine_canoniche.py
  # /monitor impara (17/11/2026): ogni rottura di impara.py (soglie, sempre, modo proposta, annullo) fa rosso il suo caso IM.
  test_monitor_impara_2026_11_17.py
  # Il giro di /monitor (#4538): impronta doppia, ponte a nome d'altri, visto ignorato, cursore su fonte troncata, testo nascosto.
  test_monitor_giorno_2026_11_20.py
  # La ripartenza (17/11/2026, #5910): ogni rottura di ripartenza.py o del passo di /inizio fa rosso il suo caso RP.
  test_ripartenza_2026_11_17.py
  # L'avvio in una chiamata (#7750): ogni rottura di avvio.py o un /inizio sopra i 9 KB fa rosso il suo caso AV.
  test_avvio.py
  # La chiusura in due chiamate (#7750): ogni rottura di chiusura.py o un /fine sopra i 9.000 byte fa rosso il suo caso CH.
  test_chiusura.py
  # Lo sportello (#4793): un modo log che manda, una cartella che non si pota, un id che resta dopo dimentica.
  test_telemetria_log_dimentica_2026_11_20.py
  # Il /fine su una sessione già chiusa (#6274): ogni rottura di fine-gia-chiusa.py o di inject-now.sh fa rosso il suo caso FG.
  test_fine_gia_chiusa.py
  # Gli avvisi di /fine (#6275): ogni rottura dell'anteprima in fine-coda.py fa rosso il suo caso FA.
  test_fine_avvisi.py
  # I testi pubblici (#6418): ogni rottura di roadmap, README, metodo o disegno fa rosso il suo caso TP.
  test_testi_pubblici.py
  # Il profilo pulito (4/12/2026): un avvio che esce con errore, un file lasciato nel repository di lavoro, la copia
  # dei settings che manca, la sandbox che non si accende o il README senza il comando che toglie Arturo fanno rosso.
  test_profilo_pulito.py
  # I workflow salvati (#7682): ogni rottura di comuni.js, dei due workflow o di CARTELLE in impacchetta.py fa rosso il suo caso WS.
  test_workflow_salvati.py
  # Gli avvisi firmati (#7712): una regola tolta per volta, AV02-AV12 rossi.
  test_avvisi.py
)

# Banchi, controprove e veleni girano in parallelo e tutti, anche dopo un rosso: un giro dice ogni rosso
# (3/11/2026: 22 minuti in fila su un Mac, cinque giri per il rilascio 0.2.0). ARTURO_GATE_LAVORI
# sceglie quanti worker; il default è uno per processore, fino a 8.
ESITO=0
python3 -B "$ROOT/tests/esegui_gate.py" esegui --root "$ROOT" --fixture "$FIXTURE/lavori" $PARZIALE_MODO $RILASCIO \
  ${ARTURO_GATE_LAVORI:+--lavori "$ARTURO_GATE_LAVORI"} ${PARTE:+--parte "$PARTE"} --py38 "$PY38" --elenchi \
  --banchi "${BANCHI[@]}" --in-fila "${IN_FILA[@]}" --banchi-py38 "${PY38_BANCHI[@]}" \
  --controprove "${BASELINE[@]}" --veleni "${VELENI[@]}" || ESITO=$?
# Il server della telemetria (server/logica.js) con un archivio e una posta finti, e le query vere
# (server/archivio.js) su SQLite in memoria: node:sqlite, Node 22 o successivo.
server_test() {
  node "$REPO/server/test.mjs" && node --no-warnings "$REPO/server/test-sql.mjs"
}
if [[ -n "$PARZIALE_MODO" ]]; then
  if [[ "$PARZIALE_MODO" == --toccati ]]; then
    # Sintassi e server girano anche con --toccati (revisione del 4/12/2026, rilievo n. 23): prima il push su dev
    # usciva qui, e un file che non si legge o un server rotto arrivavano su dev col gate verde.
    python3 -B "$ROOT/tests/esegui_gate.py" sintassi --root "$REPO" --cartella "$FIXTURE/sintassi" || ESITO=1
    if git -C "$ROOT" diff --name-only "$ARTURO_GATE_BASE" -- server/ | grep -q . \
      || git -C "$ROOT" ls-files --others --exclude-standard -- server/ | grep -q .; then
      server_test || { echo "=== ROSSO server/test.mjs o server/test-sql.mjs"; ESITO=1; }
    fi
    # Anche l'audit (rilievo n. 23, residuo chiuso il 5/12/2026): un hook senza file o un settings rotto
    # arrivavano su dev col gate del push verde.
    bash "$REPO/skills/system-audit/audit.sh" --strict || { echo "=== ROSSO skills/system-audit/audit.sh --strict"; ESITO=1; }
  fi
  echo "PARZIALE ($PARZIALE_MODO): fatti solo una parte dei lavori; per un rilascio serve un giro completo"
  [[ "$ESITO" == 0 ]] || echo "FAIL: lavori rossi, elencati sopra (=== ROSSO)" >&2
  exit "$ESITO"
fi
if [[ -n "$PARTE" && "${PARTE%%/*}" != 1 ]]; then
  salti=$(grep -c . "$ARTURO_SALTI" || true)
  [[ "$salti" == 0 ]] || sed 's/^/  /' "$ARTURO_SALTI"
  echo "PARTE $PARTE: fatti solo i lavori di questa parte (salti=$salti); server, shell, js e audit girano nella parte 1"
  if [[ "$ESITO" != 0 ]]; then
    echo "FAIL: lavori rossi, elencati sopra (=== ROSSO)"
    echo "FAIL: lavori rossi, elencati sopra (=== ROSSO)" >&2
  fi
  exit "$ESITO"
fi

server_test
# bash -n, py_compile e node --check in parallelo, gli stessi di --toccati.
uscita_sintassi=$(python3 -B "$ROOT/tests/esegui_gate.py" sintassi --root "$REPO" --cartella "$FIXTURE/sintassi") || {
  printf '%s\n' "$uscita_sintassi"
  echo "FAIL: file che non si leggono, elencati sopra (=== ROSSO sintassi)" >&2
  exit 1
}
riga_sintassi=$(printf '%s\n' "$uscita_sintassi" | grep '^SINTASSI ')
echo "$riga_sintassi"
shells=$(printf '%s\n' "$riga_sintassi" | sed -n 's/.*shell=\([0-9]*\).*/\1/p')
js=$(printf '%s\n' "$riga_sintassi" | sed -n 's/.* js=\([0-9]*\).*/\1/p')

bash "$REPO/skills/system-audit/audit.sh" --strict
salti=$(grep -c . "$ARTURO_SALTI" || true)
py38=0
[[ -z "$PY38" ]] || py38=${#PY38_BANCHI[@]}
# PASS solo col giro verde: chi legge l'ultima riga di stdout senza stderr vedeva PASS anche sui rossi
# (review del 7/11/2026, finding 90).
riepilogo=$(printf 'banchi=%s shell=%s js=%s salti=%s py38=%s' "$(( ${#BANCHI[@]} + ${#IN_FILA[@]} ))" "$shells" "$js" \
  "$salti" "$py38")
[[ "$salti" == 0 ]] || sed 's/^/  /' "$ARTURO_SALTI"
if [[ "$ESITO" != 0 ]]; then
  echo "FAIL: lavori rossi, elencati sopra (=== ROSSO); $riepilogo"
  echo "FAIL: lavori rossi, elencati sopra (=== ROSSO)" >&2
  exit "$ESITO"
fi
echo "PASS: $riepilogo"
