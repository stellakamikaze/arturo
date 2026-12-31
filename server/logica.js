// La logica del server di Arturo, senza Cloudflare dentro: validazione, tetti, email, riepilogo.
// worker.js la collega a D1 e all'invio email; test.mjs la prova con node e un archivio finto.
//
// Cosa riceve il server, e solo questo:
//   POST /v1/eventi        un lotto di eventi d'uso, con un id di installazione casuale
//   POST /v1/segnalazioni  una segnalazione di /segnala: dall'11/11/2026 Claude la scrive e la manda da solo, e dice
//                          alla persona cosa è partito; in modo manuale parte dopo che l'ha letta e approvata
//   POST /v1/feedback      il modulo di feedback del sito (/api/feedback): testo, tipo, email facoltativa.
//                          Dal 24/10/2026 il vocale non si accetta più
//   POST /v1/sito          un download dal sito (/api/sito): il comando copiato o il repository aperto
//   POST /v1/iscritti       un'email per gli aggiornamenti di Arturo (14/12/2026, #7547), col codice creato dal computer
//                          della persona nell'header x-arturo-codice. POST /v1/iscritti/togli la cancella
//   POST /v1/iscritti/sito  il modulo della landing (25/12/2026, #7673): la stessa riga, con un codice che si ricava
//                          dall'indirizzo e non arriva a nessuno. Ci si toglie dal link in fondo a un'email
//   GET  /v1/iscritti/conferma  la pagina del link ricevuto per email (23/12/2026, #7780): il suo pulsante, in POST, conferma
//   POST /v1/persona        il nome e l'email che la persona lega alla sua installazione (22/12/2026, #7749), dopo un sì
//                          suo. POST /v1/persona/togli li cancella, e lo fa anche /v1/dimentica
//   POST /v1/volta          un giorno d'uso di Volta (22/12/2026, #7503), con un id suo, dopo un sì suo. Tabella a parte
// Cosa dà, solo a chi ha il token (secret RIEPILOGO_TOKEN):
//   GET  /v1/volta/uso     quante installazioni usano Volta, e quante senza Arturo: solo conteggi, mai un id
//   GET  /v1/riepilogo     il riepilogo della settimana in JSON, con "Dove migliorare Arturo"
//   GET  /v1/segnalazioni  le ultime 50 segnalazioni, senza testo; /v1/segnalazioni/<n> una intera (27/10/2026)
//   GET  /v1/uso           chi usa Arturo, quanto e come: una riga per installazione, ultimi 30 giorni (2/11/2026),
//                          con nome ed email di chi li ha legati alla sua (22/12/2026). Il recap e le email non li portano
//   GET  /v1/iscritti      gli indirizzi da avvisare, uno per email; POST /v1/iscritti/togli toglie quello nel corpo
//   POST /v1/iscritti/chiesta  segna che a un indirizzo parte la richiesta di conferma (23/12/2026, #7780)
//   POST /v1/contributi/<n> lo stato e la risposta di una segnalazione, scritti da chi mantiene Arturo (4/11/2026)
// Lo sportello (4/11/2026, #3925): chi segnala riceve col numero un codice, che il server tiene solo come hash.
// Col codice nell'header x-arturo-codice la persona legge lo stato e la risposta, aggiunge un seguito o la ritira.
// Dal 27/11/2026 (#6770, rilievo S12) c'è anche il codice di lettura, ricavato dal primo (codiceLettura): legge e basta.
//   GET  /v1/contributi/<n>          stato, risposta, versione con la correzione (col codice o col codice di lettura)
//   POST /v1/contributi/<n>/seguito  un'aggiunta alla segnalazione (le informazioni che chi la mantiene ha chiesto)
//   POST /v1/contributi/<n>/ritira   titolo, testo, pacchetto e seguiti cancellati, resta il numero
// La cancellazione (20/11/2026, #4793): la persona cancella da sola i suoi dati dal server, con l'id della sua installazione.
//   POST /v1/dimentica      eventi, segnalazioni collegate, contatori e giorni di Volta di quell'id cancellati; il campanello dice i
//                           numeri delle segnalazioni, perché chi mantiene Arturo tolga a mano le copie su Telegram e Gmail
// Un codice sbagliato e un numero inesistente danno lo stesso 404: il numero da solo non dice se esiste.
// L'IP non viene mai salvato. Gli eventi hanno il solo giorno, mai l'ora. Il tetto delle segnalazioni per IP conta su
// un'impronta del giorno (impronta salata col token, mai l'indirizzo), che il cron del mattino dopo cancella.
// Telegram è un campanello (24/10/2026): mai il testo né l'email di chi scrive. Una segnalazione porta numero, tipo, da
// dove arriva e il link alla pagina privata (27/10/2026), un feedback numero, tipo e origine. Anche l'email è un
// campanello, salvo con TESTO_NELLE_EMAIL = "si" (24/12/2026): allora porta titolo e testo, mai contatto né pacchetto.
// Un'aggiunta arriva per email, col suo testo, solo con AGGIUNTE_NELLE_EMAIL = "si" (#7812).

import { DATA_A_NUMERO } from "./versioni.js";
import { pagina, sezione, scheda, codice, crudo, daMarkdown, sezioniMarkdown } from "./email.js";
import { recapGiorno, recapSettimana, righeGiorno } from "./recap.js";

// Le liste chiuse dei valori (24/10/2026). Prima guardia, chiede, confermata ed errore accettavano qualunque
// slug, e comando qualunque nome: un client modificato o un hook personale con un nome parlante
// ("hook-di-rossi") arrivava fino al riepilogo. Il Worker non legge file: i nomi sono copiati qui dal
// repository, e il banco TF03 (tests/test_telemetria_f1_2026_10_24.py) li confronta con il codice e con
// bin/telemetria.py. Un valore fuori lista si scarta e si conta.
// GUARDIE: gli hook che registrano guardia, chiede, confermata o errore. In hooks/bash-dispatcher.sh i nomi
// passati a run_guard; in hooks/web-egress-guard.py e hooks/protect_claude_md.py quelli passati a chiede() e
// a registra("errore").
export const GUARDIE = ["block-dangerous.py", "commit-secret-gate.py", "comms-guard.py", "data-guard.py", "exfil-guard.py",
  "gh-destructive-guard.py", "protect_claude_md.py", "web-egress-guard.py"];
// REGOLE: il suffisso .<regola> che bash-dispatcher.sh aggiunge al nome della guardia (riga "REGOLA:").
// block-dangerous: i nomi passati a _ask() in hooks/block-dangerous.py. commit-secret-gate: le famiglie del
// segreto, mai il nome del fornitore, e i tre casi senza segreto (_regola("scaduta"), _ask("repo-ignoto"),
// _ask("scansione-fallita")).
export const REGOLE = {
  "block-dangerous.py": ["avvio-automatico", "claude-md", "config", "config-git", "docker-volumi", "find-delete", "git-clean", "rm-cartella",
    "rm-ignoto", "rm-illeggibile", "rm-protetto", "rm-xargs", "rmtree-cartella", "rmtree-illeggibile", "rmtree-variabile",
    "sblocco", "sblocco-claude-md", "sed-w", "sed-e", "segreto", "git-ramo", "git-stash", "git-destinazione", "git-amend", "git-worktree",
    "scarica-esegue", "codice-nascosto", "git-scarta", "sposta-cartella", "docker-monta"],
  "commit-secret-gate.py": ["segreto-cloud", "segreto-token", "segreto-password", "segreto-chiave-privata", "segreto-altro",
    "scaduta", "repo-ignoto", "scansione-fallita"],
  // 21/11/2026, #5762: exfil-guard e data-guard i nomi passati a _ask(); comms-guard la famiglia del canale, mai il servizio.
  "comms-guard.py": ["email", "email-inoltro", "mailto", "applescript", "chat", "api-invio"],
  "data-guard.py": ["sql-distruttivo", "delete-senza-where", "docker-volumi", "rsync-remota", "rsync-locale", "robocopy", "reg-delete", "db-sovrascritto"],
  "exfil-guard.py": ["upload-nascosto", "upload-esterno", "dev-tcp", "pipe-rete", "nc-esterno"],
};
// CAUSE: perché il controllo di una guardia non è arrivato in fondo (21/11/2026, #5761). Il suffisso .<causa> che
// bash-dispatcher.sh aggiunge al nome della guardia nell'evento errore (riga "CAUSA:"). Lo stesso elenco sta in
// hooks/commit-secret-gate.py e in bin/telemetria.py (banco SC05, tests/test_scansione_causa_2026_11_21.py).
export const CAUSE = {
  "commit-secret-gate.py": ["strumento-mancante", "tempo-scaduto", "errore", "troppi-file"],
};
// COMANDI: i file di commands/, lo stesso elenco di COMANDI in bin/telemetria.py (banco M10). Il client manda
// "altro" per un comando che non è di Arturo: il server lo accetta, il nome vero non esce mai.
export const COMANDI = ["aggiorna", "creaskill", "diagnosi", "fine", "guidami", "inizio", "novita", "proponi", "segnala", "setup", "sparring", "voce"];
// SKILL: le cartelle di skills/ e le skill d'ingresso dei kit, lo stesso elenco di SKILL in bin/telemetria.py (banco TS01, 3/11/2026). Come per i
// comandi, una skill della persona arriva come "altro".
export const SKILL = ["anatomy", "arturo", "bandi", "concetti", "conti", "diagram-design", "dichiarazione", "humanizer", "italiano-semplificato", "monitor", "prompt-master", "revisione", "ricerca", "riunioni", "seogeo", "system-audit", "testi", "todo", "visivo"];
// Le skill uscite (3/11/2026: i mod gws e riscrivi-bash, diventati hook; poi i sei mod diventati parti di skills/arturo):
// un client fino alla 0.2.x le manda ancora.
// Restano accettate per non scartare le skill di quei client; da togliere quando nessun client attivo le manda più.
export const SKILL_USCITE = ["apri", "cache-fredda", "dafare", "gws", "redazione-segreti", "riscrivi-bash", "rotazione", "testata"];

// I nomi di Arturo che la deriva può dire oltre la forma (24/10/2026). La regex di `deriva` resta uguale, lettera per
// lettera, a quella del client (banco A01): la chiusura sta in derivaPubblica, come percorso_pubblico nel client.
// Un client di prima di F1, o uno modificato, mandava anche i file della persona (file:skills/clienti-rossi/SKILL.md,
// file:preventivo-rossi.md) e il recap li stampava. Qui sono chiusi i file della radice, le voci di skills/, agents/,
// commands/, hooks/ e workflows/, dove la persona crea cose sue con nomi suoi, e gli hook di settings.json.
// Le altre radici (bin, docs, tests...) dal 8/11/2026 (review del 7/11, finding 37 e 38) escono come
// `file:<radice>/altro`: un clone senza upstream prendeva il repository della persona per Arturo, e
// file:docs/preventivo-clienti-rossi.md arrivava intero; un POST di chiunque metteva un testo suo nella nota di un task.
// Il banco TF05 (tests/test_telemetria_f1_2026_10_24.py) confronta questi elenchi col repository.
export const DERIVA_NOMI = {
  radice: [".gitattributes", ".gitignore", "LICENSE", "NOVITA.md", "PRODUCT.md", "PROGETTO.md", "README.md", "ROADMAP.md", "SECURITY.md", "VERSIONI.md",
    "package.json", "settings.json"],
  skills: ["anatomy", "arturo", "concetti", "diagram-design", "dichiarazione", "humanizer", "italiano-semplificato", "monitor", "prompt-master", "revisione", "system-audit", "todo"],
  agents: ["architecture-reviewer.md", "bug-finder.md", "fact-checker.md", "performance-profiler.md", "researcher.md", "monitor-lettore.md",
    "structural-completeness-reviewer.md", "test-runner.md", "ui-ux-consultant.md"],
  commands: COMANDI.map((c) => `${c}.md`),
  hooks: ["agente-worktree.py", "aspetto_valori.py", "avvio-fetch.py", "avvio_passi.py", "bash-dispatcher.sh", "block-dangerous.py", "bozze-mcp-auto-approve.py",
    "carta-sessione.py", "commit-secret-gate.py", "comms-guard.py", "comms-prefilter.py", "context-monitor.js", "context-monitor.py",
    "continua.py", "controlla-config.py", "credential-leak-scanner.py", "data-guard.py", "deriva.py", "dispatcher.py", "emoji_remover.py", "estensione-skill.py",
    "evento_bash.py", "exfil-guard.py", "fiducia.py", "fine_turno.py", "forma_comando.py", "gh-destructive-guard.py", "guardia_persona.py", "gws-esito.py", "gws-token-health.py",
    "herdr-permesso.py", "herdr-stato-windows.py", "herdr-stato.sh", "heredoc.py", "hub.py", "inject-now.py", "inject-now.sh", "input-notifier-start.sh", "melchior-postwrite.py", "melchior_match.py",
    "memory-autoload.py", "memory-comando.py", "memory-firma.py", "memory-retrieve.py", "memory-write-scanner.py", "metodo.sh", "nel_processo.py", "prefiltro_bash.py",
    "prefiltro_regex.py", "profilo.py", "prompt-injection-scanner.py", "protect_claude_md.py", "radici.py", "regola-worktree.py", "scheda-terminale.py", "scheda_file.py",
    "scoperta-indice.py", "session-end.sh", "session-start.sh", "statusline.js", "subagent-memory-context.py", "titolo-sessione.py",
    "typecheck-after-edit.py", "web-egress-guard.py"],
  // I workflow salvati (19/12/2026, #7689): in ~/.claude/workflows la persona tiene anche i suoi.
  workflows: ["correzione-rilievi.workflow.js", "revisione-aree.workflow.js"],
};
// Gli hook che il settings.json di Arturo dichiara (hook_dichiarati in hooks/deriva.py), più "tutti" per disableAllHooks.
export const DERIVA_HOOK = ["agente-worktree.py", "carta-sessione.py", "continua.py", "gws-token-health.py", "herdr-permesso.py", "herdr-stato.sh", "hub.py", "input-notifier-start.sh", "melchior-postwrite.py",
  "scheda-terminale.py", "scoperta-indice.py", "session-end.sh", "session-start.sh", "subagent-memory-context.py", "titolo-sessione.py",
  "typecheck-after-edit.py"];

// Il valore della deriva che si salva: un nome fuori elenco diventa `file:altro` o `hook:altro`, come nel client. Non si
// scarta: l'elenco corrente di un'installazione (le righe dopo `insieme:<n>`) resta intero, e il recap dice che c'era.
export function derivaPubblica(valore) {
  if (valore.startsWith("hook:")) return DERIVA_HOOK.includes(valore.slice(5)) || valore === "hook:tutti" ? valore : "hook:altro";
  if (!valore.startsWith("file:")) return valore;
  const [radice, nome, ...resto] = valore.slice(5).split("/");
  if (nome === undefined) return radice === "altro" || DERIVA_NOMI.radice.includes(radice) ? valore : "file:altro";
  if (radice === "radice") return "file:altro";
  if (!Object.hasOwn(DERIVA_NOMI, radice)) return `file:${radice}/altro`;
  return DERIVA_NOMI[radice].includes(nome) && (radice !== "skills" || resto.length) ? valore : "file:altro";
}

// Il valore della deriva come lo dicono la nota di un task e il recap: solo nomi degli elenchi chiusi. Di una skill
// di Arturo resta il nome della skill, senza il percorso dentro (review del 7/11, finding 37).
export function derivaInBreve(valore) {
  const v = derivaPubblica(valore);
  if (v.startsWith("hook:")) return v.slice(5);
  if (!v.startsWith("file:")) return "altro";
  const [radice, nome] = v.slice(5).split("/");
  return nome === undefined ? radice : `${radice}/${nome}`;
}

// La versione che si salva: il rilascio di Arturo (rilascio()), senza il conteggio e l'hash dei commit della persona, oppure
// "sconosciuta" (24/10/2026). Prima passava ogni testo con la forma di VERSIONE: un tag della persona come "v-clienti-rossi"
// arrivava nel D1, negli avvisi su Telegram, nell'email della config rotta e in "Versioni in uso". Una versione senza la
// forma di VERSIONE resta un lotto malformato (400).
export function versionePubblica(versione) {
  return rilascio(versione) || "sconosciuta";
}

const esatto = (v) => v.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const unoDi = (valori) => new RegExp(`^(${valori.map(esatto).join("|")})$`);
const conSuffisso = (elenco) => Object.entries(elenco).flatMap(([g, nomi]) => nomi.map((n) => `${g}.${n}`));
const GUARDIA_E_REGOLA = unoDi([...GUARDIE, ...conSuffisso(REGOLE)]);
// errore accetta ancora le regole, come fino al 21/11/2026, e in più le cause.
const GUARDIA_E_CAUSA = unoDi([...GUARDIE, ...conSuffisso(REGOLE), ...conSuffisso(CAUSE)]);

// L'elenco chiuso degli eventi. Lo stesso elenco sta in bin/telemetria.py e nel README:
// il banco M09 controlla che coincidano, salvo gli eventi vecchi che il client non manda più.
export const EVENTI = {
  // Dal 14/11/2026 la forma dell'installazione: plugin o clone (vuoto da una versione di prima).
  sessione: /^(|plugin|clone)$/,
  comando: unoDi([...COMANDI, "altro"]),
  guardia: GUARDIA_E_REGOLA,
  aggiorna: /^(applicato|conflitto|fallito|rifiutato|indietro|scartato|automatico|rinviato|bloccato-firma|bloccato-verifica|bloccato-storia|bloccato-versione|manuale|bloccato-modifiche|bloccato-attesa|non-partito)$/,
  segnalazione: /^(problema|proposta|integrazione)$/,
  // La distanza fra la config della persona e quella di Arturo: un `insieme:<n>` apre l'elenco
  // corrente, seguito da n righe. Dei file esce solo il percorso dentro Arturo, che è pubblico.
  // Il percorso è relativo, senza "..", e comincia da una radice di Arturo o è un file della radice.
  deriva: /^(insieme:\d{1,3}|hook:[a-z0-9_.-]{1,60}|file:(?!.*\.\.)((agents|bin|commands|docs|firme|hooks|kit|output-styles|server|shared|skills|tests|tools|workflows|\.github)\/[A-Za-z0-9_.\/-]{1,70}|[A-Za-z0-9_.-]{1,40}))$/,
  config: /^rotta-(settings|conflitto|rebase|hook)$/,
  // Dal 15/10/2026, per il miglioramento di Arturo. In coda, nello stesso ordine di bin/telemetria.py.
  setup: /^(fase:(10|[0-9][a-z]?)|fine)$/,
  chiede: GUARDIA_E_REGOLA,
  confermata: GUARDIA_E_REGOLA,
  errore: GUARDIA_E_CAUSA,
  claude: /^\d{1,3}\.\d{1,3}\.\d{1,4}$/,
  // Dal 3/11/2026 (#4540): alla chiusura della sessione la durata e i messaggi della persona in fasce, e le skill usate.
  durata: /^(<5m|5-30m|30m-2h|>2h)$/,
  turni: /^(1|2-5|6-20|>20)$/,
  skill: unoDi([...SKILL, ...SKILL_USCITE, "altro"]),
  // Dal 3/11/2026: un banco delle guardie diventato rosso su un computer (tests/banchi-avvio.sh).
  banchi: /^test[a-z0-9_-]{1,56}\.py$/,
  // Dal 15/11/2026 (M7 della memoria, #5672): se la memoria serve. Accesa o spenta con le note in fasce, una volta al
  // giorno; per sessione le note proposte e quelle aperte, in fasce; un handoff scritto da solo; chi apre /inizio.
  memoria: /^(spenta|accesa:(0|1-10|11-50|51-200|>200))$/,
  richiamo: /^(0|1|2-5|6-20|>20)\/(0|1|2-5|6-20|>20)$/,
  salvataggio: /^automatico$/,
  inizio: /^(persona|rotazione)$/,
  // Dal 23/11/2026 (revisione del 22/11, A6): una conferma chiesta da una guardia a cui ha detto sì il giudice dei permessi,
  // non la persona. Prima contava come `confermata`, e una guardia sembrava chiedere a vuoto.
  giudicata: GUARDIA_E_REGOLA,
  // Dal 13/12/2026 (#7503). Il server li accetta prima del client, perché un evento che non conosce lo scarta e il dato si
  // perde. `attiva`: un giorno in cui la persona ha scritto almeno un messaggio, e da dove. `macchina`: una riga per
  // chiave, il sistema con la sua versione maggiore e il chip. Niente RAM, modello o nome del computer: con poche
  // installazioni, insieme indicano una persona. Il client non li manda finché la persona non ha detto sì alla privacy nuova.
  attiva: /^(terminale|volta|altro)$/,
  macchina: /^(so:(mac-\d{2}|win-\d{2}|linux|altro)|chip:(arm64|x64|altro))$/,
};
// Le soglie della ritenzione: installazioni ancora vive dopo 7, 30 e 60 giorni dalla prima volta.
// Sessanta giorni è il criterio di successo di Arturo (uso vivo dopo due mesi).
export const RITENZIONE = [7, 30, 60];
export const TIPI = ["problema", "proposta", "integrazione"];
// Lo sportello (4/11/2026, #3925). Gli stati che chi mantiene Arturo assegna, più "ritirata", che assegna solo la
// persona col suo codice. Le voci del pacchetto tecnico sono le caselle dell'anteprima di /segnala (bin/segnala.py,
// VOCI_PACCHETTO): la voce "collega" non viaggia nel pacchetto, diventa l'id dell'installazione.
export const STATI = ["ricevuta", "serve-info", "in-lavoro", "chiusa", "rifiutata"];
export const VOCI_PACCHETTO = ["ambiente", "banchi", "config", "deriva", "errore"];
export const ORIGINI = ["segnala", "avvio", "fine", "revisione"];
export const SISTEMI = ["Darwin", "Linux", "Windows", "altro"];
export const LIMITI = {
  corpoEventi: 64 * 1024,
  // Dal 4/11/2026 il corpo porta anche il pacchetto tecnico: 16000 caratteri di testo più cinque voci da 4000.
  corpoSegnalazione: 48 * 1024,
  vocePacchetto: 4000,
  risposta: 4000,
  seguito: 8000,
  seguitiPerSegnalazione: 10,
  // Il pacchetto tecnico si svuota prima del testo: serve alla diagnosi, non alla storia.
  pacchettoGiorni: 90,
  eventiPerLotto: 500,
  // Un computer usato tutto il giorno fa circa 800 eventi (#5996, 17/11/2026): 500 fermava la coda.
  eventiPerGiorno: 2000,
  eventiTotaliPerGiorno: 100000,
  // Le installazioni nuove accettate in un giorno (8/11/2026, review del 7/11, finding 40): il tetto per installazione
  // si aggirava con un id nuovo a ogni POST, e da un solo IP 200 lotti riempivano il server per il giorno.
  installazioniNuovePerGiorno: 50,
  // Lo stesso tetto per rete (23/12/2026): prima un solo IP riempiva le 50 in un minuto. Chi è oltre aspetta domani, e non perde
  // niente: gli eventi restano in coda sul suo computer.
  installazioniNuovePerIp: 10,
  // La deriva (finding 37 e 41): al massimo tanti task per email, il resto in una riga; al massimo tante installazioni
  // lette, prima quelle viste in più giorni.
  taskDerivaPerEmail: 10,
  derivaInstallazioni: 100,
  segnalazioniPerGiorno: 200,
  // I tetti per mittente (revisione di sicurezza del 5/12/2026): prima un solo IP, al ritmo del limite di Cloudflare
  // (10 al minuto), riempiva in 20 minuti le 200 del giorno e nessuno poteva più segnalare. Un IPv6 conta per il
  // suo /64. Chi non ha un'installazione vista dal server in due giorni diversi usa al massimo le "sconosciute": il resto delle 200
  // resta a chi Arturo lo usa. /segnala da solo ne manda al massimo 10 al giorno (docs/privacy.md).
  segnalazioniPerIp: 20,
  segnalazioniPerInstallazione: 10,
  segnalazioniSconosciutePerGiorno: 150,
  segnalazioniInElenco: 50,
  // Il contatto di chi segnala (10/11/2026): il nome come lo scrive la persona, l'email col tetto del feedback.
  contattoNome: 80,
  contattoEmail: 200,
  // Gli iscritti agli aggiornamenti (14/12/2026, #7547): chiunque può mandare un indirizzo, quindi un tetto per rete e
  // uno per giorno. Togliersi non ha un tetto del giorno: resta il solo limite al minuto.
  iscrittiPerIp: 10,
  iscrittiPerGiorno: 200,
  // Il modulo del sito ha i suoi (31/12/2026), come il feedback: 100 per rete, quella del server della landing, e 300 in tutto.
  // Non consuma le iscrizioni fatte da dentro Arturo, e queste non consumano le sue.
  iscrittiSitoPerIp: 100,
  iscrittiSitoPerGiorno: 300,
  // La conferma per email (23/12/2026, #7780): il link vale 30 giorni, e per 30 giorni allo stesso indirizzo non ne parte un'altra.
  confermaGiorni: 30,
  // Il nome legato all'installazione (22/12/2026, #7749): gli stessi tetti degli iscritti, per lo stesso motivo.
  personePerIp: 10,
  personePerGiorno: 200,
  // Volta (22/12/2026, #7503): contatori suoi, così non consuma i tetti di Arturo. Una riga per giorno e installazione.
  voltaNuovePerGiorno: 50,
  voltaTotaliPerGiorno: 5000,
  // Un sistema o una funzione con meno installazioni di così non esce per nome: con pochi tester indicherebbe una persona.
  voltaGruppoMinimo: 5,
  // Due tetti separati (16/10/2026): le segnalazioni, che chiunque può mandare, non consumano le
  // email delle config rotte.
  emailRottePerGiorno: 20,
  // Per rete (23/12/2026): prima 20 lotti finti da un IP spegnevano per il giorno l'email che dice che le guardie non girano.
  // Oltre, la config rotta resta nel recap del mattino.
  emailRottePerIp: 5,
  emailSegnalazioniPerGiorno: 20,
  // Le aggiunte (24/12/2026, #7812) hanno il loro: dieci per segnalazione finirebbero le email delle segnalazioni nuove.
  emailAggiuntePerGiorno: 20,
  // Gli avvisi su Telegram che un POST senza autenticazione può far partire: oltre il tetto il dato si salva, il
  // messaggio no (review di sicurezza del 16/10/2026).
  avvisiInstallazioniPerGiorno: 20,
  avvisiSetupPerGiorno: 20,
  avvisiSegnalazioniPerGiorno: 30,
  // Una data dichiarata dal client più vecchia di così si scarta e va nel contatore "vecchi". Fino al 12/12/2026 il limite
  // era 7 e la data diventava il giorno del server: chi tornava dopo una pausa risultava attivo tutto insieme (#7503).
  giorniIndietro: 60,
  guardieFrequenti: 5,
  // Le statistiche delle guardie contano solo installazioni viste in almeno tanti giorni diversi (#3507).
  giorniGuardie: 2,
  conservazioneGiorni: 365,
  // Il sito (16/10/2026): il modulo di feedback e i download. Il vocale non si accetta più dal 24/10/2026, e
  // dal 25/10/2026 il tetto del corpo è quello di un messaggio scritto (Federico: "voglio solo messaggi
  // scritti"): 4000 caratteri ed email stanno larghi in 64 KB, un vocale vero non entra e torna 413.
  // Il modulo del sito arriva tutto con l'IP del server della landing: per lui il tetto per rete è il totale di prima, 100. Il
  // totale è salito a 300 (23/12/2026), così chi scrive al Worker da un altro IP non toglie posto a chi usa il modulo.
  feedbackPerGiorno: 300,
  feedbackPerIp: 100,
  feedbackTesto: 4000,
  feedbackCorpo: 64 * 1024,
  // I contatori che non fermano niente (31/12/2026): eventi scartati o vecchi e download. Oltre, il numero resta lì.
  scartatiPerGiorno: 100000,
  sitoPerGiorno: 5000,
  // Installazioni rimaste indietro (23/10/2026): attive negli ultimi `fermaGiorni` giorni, senza un rilascio
  // uscito da almeno altrettanti. Su Telegram al massimo una volta ogni `avvisoIndietroOgni` giorni per
  // installazione, e non più di `avvisiIndietroPerGiorno` al giorno.
  fermaGiorni: 3,
  // Il riepilogo del lunedì guarda più indietro (#5640, 1/12/2026): un'installazione ferma che non lavora da più di
  // `fermaGiorni` giorni usciva dal riepilogo, e il ciclo del lunedì non la segnalava proprio quando serviva.
  fermaSettimanaGiorni: 30,
  // Chi si aggiorna da solo ma apre Claude Code ogni 3-4 giorni resta sempre un rilascio indietro: il nuovo arriva alla
  // chiusura, e si vede alla sessione dopo (22/12/2026, #6849). Se l'ultimo esito è "automatico" conta solo oltre tanti giorni.
  fermaAutomaticoGiorni: 14,
  avvisoIndietroOgni: 7,
  avvisiIndietroPerGiorno: 5,
};

const FEEDBACK_TIPI = ["problema", "idea", "installazione", "altro"];
const SITO_TIPI = ["download", "github"];
const ROTTE_SITO = ["/v1/feedback", "/v1/sito", "/v1/iscritti/sito"];
const SITO_SISTEMI = ["mac", "win", ""];

const ID = /^[A-Za-z0-9-]{8,64}$/;
const CODICE = /^[0-9a-f]{32}$/;
const GIORNO = /^\d{4}-\d{2}-\d{2}$/;
// La versione è l'ultimo tag di rilascio raggiungibile (`git describe --tags --abbrev=0`, bin/telemetria.py), oppure
// "sconosciuta". Niente testo libero: finisce nel riepilogo che legge la routine del lunedì. Si salva solo il rilascio
// (versionePubblica).
const VERSIONE = /^[A-Za-z0-9._+-]{1,60}$/;

export function oggi(adesso = new Date()) {
  return adesso.toISOString().slice(0, 10);
}

// Un giorno che esiste (23/12/2026): GIORNO guarda solo la forma, e "2026-12-00" passava. Una data così faceva cadere GET /v1/uso.
export function giornoVero(giorno) {
  if (typeof giorno !== "string" || !GIORNO.test(giorno)) return false;
  const quando = new Date(`${giorno}T00:00:00Z`);
  return !Number.isNaN(quando.getTime()) && oggi(quando) === giorno;
}

export const giornoMeno = (giorno, n) => oggi(new Date(Date.parse(`${giorno}T00:00:00Z`) - n * 86400000));

// Il rilascio di una versione, senza i commit della persona: "v0.2.0-1-gdf1c2d0" -> "v0.2.0". Dal 3/11/2026 la versione
// è un numero. Una copia installata prima manda ancora la data del rilascio ("v2026-10-19.2"), e qui diventa il suo
// numero (versioni.js). Una data che non è stata un rilascio, o una versione senza rilascio (sconosciuta, un ramo di
// prova), dà null.
export function rilascio(versione) {
  const m = /^(v\d{1,4}\.\d{1,4}\.\d{1,6}|v\d{4}-\d{2}-\d{2}(?:\.\d+)?)(?:-\d+-g[0-9a-f]+)?$/.exec(versione || "");
  if (!m) return null;
  return m[1].includes("-") ? DATA_A_NUMERO[m[1]] || null : m[1];
}

export function confronta(a, b) {
  const x = a.slice(1).split(".").map(Number);
  const y = b.slice(1).split(".").map(Number);
  return x[0] - y[0] || x[1] - y[1] || x[2] - y[2];
}

const NOTI = new Set(Object.values(DATA_A_NUMERO));

// Le installazioni rimaste indietro (23/10/2026). Un'installazione è restata quattro giorni alla v2026-10-19.2, che
// rinviava l'aggiornamento automatico con Chrome aperto, e un'altra prima di lei alla v2026-10-15.2: un
// difetto dell'aggiornamento impedisce l'aggiornamento che lo corregge, e solo un /aggiorna a mano lo sblocca.
// `attive`: {installazione, versione, ultima} con la versione dell'ultimo evento. `versioni`: {versione, prima},
// il primo giorno in cui il server l'ha vista, e `n`, quante installazioni l'hanno mandata. Un rilascio conta se è
// uscito da almeno `fermaGiorni` giorni e se è vero: un rilascio a data della tabella, oppure un numero mandato da
// almeno due installazioni. Così una versione inventata da un lotto non fa sembrare indietro tutti.
export function calcolaIndietro(attive, versioni, al, giorni = LIMITI.fermaGiorni) {
  const soglia = giornoMeno(al, giorni);
  const uscita = new Map();
  const viste = new Map();
  for (const v of versioni) {
    const r = rilascio(v.versione);
    if (!r) continue;
    viste.set(r, (viste.get(r) || 0) + (Number(v.n) || 0));
    if (!uscita.has(r) || v.prima < uscita.get(r)) uscita.set(r, v.prima);
  }
  for (const r of [...uscita.keys()]) if (!NOTI.has(r) && viste.get(r) < 2) uscita.delete(r);
  const maturi = [...uscita].filter(([, prima]) => prima <= soglia).map(([r]) => r).sort(confronta);
  const fuori = [];
  for (const a of attive) {
    const r = rilascio(a.versione);
    if (!r) continue;
    const mancanti = maturi.filter((m) => confronta(m, r) > 0);
    if (!mancanti.length) continue;
    fuori.push({ installazione: a.installazione, rilascio: r, ultima: a.ultima, nuovo: mancanti[mancanti.length - 1],
      dal: uscita.get(mancanti[0]) });
  }
  return fuori.sort((x, y) => (x.dal < y.dal ? -1 : x.dal > y.dal ? 1 : 0));
}

// Le installazioni attive con una versione che non è un rilascio (revisione del 22/11/2026, A14): calcolaIndietro le salta,
// perché non sa a quale rilascio sono. Senza questa riga un'installazione "sconosciuta" non risultava mai ferma.
export function sconosciute(attive) {
  return (attive || []).filter((a) => !rilascio(a.versione)).map((a) => ({ installazione: a.installazione, versione: a.versione || "",
    ultima: a.ultima })).sort((x, y) => (x.installazione < y.installazione ? -1 : 1));
}

// nosniff e no-store su ogni risposta (revisione siti del 19/11/2026, #6124): sono dati di una persona o
// di un modulo, non pagine da tenere in cache.
// La pagina della conferma: niente script, niente risorse da fuori, e il gettone non esce nel referrer.
const ROTTA_CONFERMA = "/v1/iscritti/conferma";
function paginaConferma(status, titolo, testo, gettone = "") {
  const modulo = gettone ? `<form method="post" action="${ROTTA_CONFERMA}?g=${gettone}"><button>Confermo l'iscrizione</button></form>` : "";
  return new Response(`<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta name="robots" content="noindex"><title>${titolo} · Arturo</title><style>
:root{color-scheme:light dark}body{font:1.125rem/1.5 system-ui,sans-serif;max-width:32rem;margin:15vh auto;padding:0 1.5rem}
h1{font-size:1.75rem;line-height:1.2}button{font:inherit;font-weight:600;padding:.75rem 1.25rem;border:0;border-radius:.5rem;background:#1a4fd6;color:#fff;cursor:pointer}
button:focus-visible{outline:3px solid currentColor;outline-offset:3px}</style></head>
<body><main><h1>${titolo}</h1><p>${testo}</p>${modulo}</main></body></html>`,
  { status, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "referrer-policy": "same-origin",
    "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'" } });
}

function risposta(status, dati) {
  return new Response(JSON.stringify(dati), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "x-content-type-options": "nosniff", "cache-control": "no-store" },
  });
}

// Il tetto vale mentre si legge, anche senza content-length (invio a pezzi): prima leggeva tutto il corpo (#6124).
async function leggiJson(request, limite) {
  const corpo = await corpoLimitato(request, limite);
  if (corpo === null) return { errore: risposta(413, { errore: "troppo grande" }) };
  try {
    return { dati: JSON.parse(new TextDecoder().decode(corpo)) };
  } catch {
    return { errore: risposta(400, { errore: "JSON non valido" }) };
  }
}

function testoCorto(valore, massimo) {
  return typeof valore === "string" && valore.length <= massimo ? valore : null;
}

// Le righe valide di un lotto e quante se ne scartano, oppure il motivo per cui il lotto intero non vale.
// Dal 24/10/2026 il lotto passa in parte: un evento fuori elenco si scarta e si conta, gli altri si salvano.
// Prima un solo evento ignoto faceva rispondere 400, e il client toglieva dalla coda anche gli eventi buoni.
// Il motivo resta per il lotto malformato: base mancante o storta, eventi che non sono un elenco.
export function validaLotto(dati, giornoServer) {
  if (!dati || typeof dati !== "object") return { motivo: "corpo mancante" };
  const { installazione, versione, sistema, eventi } = dati;
  if (typeof installazione !== "string" || !ID.test(installazione)) return { motivo: "installazione non valida" };
  if (typeof versione !== "string" || !VERSIONE.test(versione)) return { motivo: "versione non valida" };
  const pubblica = versionePubblica(versione);
  if (!SISTEMI.includes(sistema)) return { motivo: "sistema non valido" };
  if (!Array.isArray(eventi) || eventi.length === 0 || eventi.length > LIMITI.eventiPerLotto) return { motivo: "eventi mancanti o troppi" };
  const righe = [];
  let scartati = 0;
  let vecchi = 0;
  const minimo = giorniFa(new Date(`${giornoServer}T12:00:00Z`), LIMITI.giorniIndietro);
  for (const e of eventi) {
    // Solo le chiavi proprie di EVENTI: "constructor" o "__proto__" non sono eventi.
    const regola = e && typeof e === "object" && typeof e.evento === "string" && Object.hasOwn(EVENTI, e.evento) ? EVENTI[e.evento] : null;
    const valore = regola ? (e.valore ?? "") : null;
    if (!regola || typeof valore !== "string" || !regola.test(valore)) {
      scartati++;
      continue;
    }
    // Un giorno nel futuro, malformato o che non esiste diventa il giorno del server; uno troppo vecchio si scarta e si conta.
    const giorno = giornoVero(e.giorno) && e.giorno <= giornoServer ? e.giorno : giornoServer;
    if (giorno < minimo) {
      vecchi++;
      continue;
    }
    righe.push({ giorno, installazione, versione: pubblica, sistema, evento: e.evento,
      valore: e.evento === "deriva" ? derivaPubblica(valore) : valore });
  }
  return { righe, scartati, vecchi, installazione };
}

// Il contatto di chi segnala (10/11/2026): nome ed email che la persona ha dato una volta con `arturo contatto`,
// per essere ricontattata sulle sue segnalazioni. Facoltativo. Un contatto malformato non ferma la segnalazione:
// si scarta, e la risposta lo dice. Non va mai nei campanelli, nel recap o nella telemetria (R18, V60).
export const RE_EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
// RE_EMAIL guarda solo la forma ed è la stessa di bin/contatto.py (banco CT09). Il server ci aggiunge i segni che un indirizzo vero
// non porta (23/12/2026): parentesi, virgolette e caratteri invisibili prima passavano, e il programma della newsletter si
// fermava lì. Le lettere accentate restano buone, anche nel dominio.
const EMAIL_NOME_FUORI = /[<>()[\]\\,;:"`\u0000-\u001f\u007f-\u009f\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]|^\.|\.$|\.\./;
const EMAIL_DOMINIO = /^[\p{L}\p{N}]([\p{L}\p{M}\p{N}-]*[\p{L}\p{M}\p{N}])?(\.[\p{L}\p{N}]([\p{L}\p{M}\p{N}-]*[\p{L}\p{M}\p{N}])?)*\.[\p{L}\p{M}\p{N}-]*[\p{L}\p{M}\p{N}]{2}$/u;
export function emailValida(email) {
  if (typeof email !== "string" || !RE_EMAIL.test(email)) return false;
  const [nome, dominio] = email.split("@");
  return nome.length <= 64 && !EMAIL_NOME_FUORI.test(nome) && EMAIL_DOMINIO.test(dominio);
}
export function validaContatto(c) {
  if (c === undefined || c === null) return { contatto: null };
  if (typeof c !== "object" || Array.isArray(c)) return { contatto: null, scartato: true };
  const nome = typeof c.nome === "string" ? c.nome.trim() : "";
  const email = typeof c.email === "string" ? c.email.trim() : "";
  if (!nome && !email) return { contatto: null };
  if (nome.length > LIMITI.contattoNome || /[\u0000-\u001f\u007f]/.test(nome)) return { contatto: null, scartato: true };
  if (!email || email.length > LIMITI.contattoEmail || !emailValida(email)) return { contatto: null, scartato: true };
  return { contatto: { nome, email } };
}

// L'iscrizione agli aggiornamenti (14/12/2026, #7547): l'email, il nome se c'è e la versione del testo a cui la persona ha
// detto sì. Parte da CONSENSO_AGGIORNAMENTI: il consenso 1 è quello delle segnalazioni e qui non vale.
export const CONSENSO_AGGIORNAMENTI = 2;
export function validaIscritto(dati) {
  if (!dati || typeof dati !== "object" || Array.isArray(dati)) return { motivo: "corpo mancante" };
  const { contatto } = validaContatto(dati);
  if (!contatto) return { motivo: "email o nome non validi" };
  if (!Number.isInteger(dati.consenso) || dati.consenso < CONSENSO_AGGIORNAMENTI || dati.consenso > 99) return { motivo: "consenso mancante" };
  return { iscritto: { ...contatto, consenso: dati.consenso } };
}

// Il nome legato all'installazione (22/12/2026, #7749): il solo dato che unisce un indirizzo agli eventi d'uso. Il consenso
// parte da 3: quello delle segnalazioni (1) e quello degli aggiornamenti (2) qui non valgono.
export const CONSENSO_PERSONA = 3;
export function validaPersona(dati) {
  if (!dati || typeof dati !== "object" || Array.isArray(dati)) return { motivo: "corpo mancante" };
  if (typeof dati.installazione !== "string" || !ID.test(dati.installazione)) return { motivo: "installazione non valida" };
  const { contatto } = validaContatto(dati);
  if (!contatto) return { motivo: "email o nome non validi" };
  if (!Number.isInteger(dati.consenso) || dati.consenso < CONSENSO_PERSONA || dati.consenso > 99) return { motivo: "consenso mancante" };
  return { persona: { ...contatto, installazione: dati.installazione, consenso: dati.consenso } };
}

// Un giorno d'uso di Volta (22/12/2026, #7503). Ogni campo viene da un elenco chiuso o è un numero di versione: niente nomi
// di progetti, macchine o schede, niente testi, mai l'ora. Gli stessi elenchi stanno nel mod di Volta
// (arturo/mods/arturo/volta_telemetria.py). `arturo` dice se sullo stesso computer c'è Arturo e se manda i suoi dati: serve a
// non contare due volte chi usa tutti e due, senza unire i due id.
export const CONSENSO_VOLTA = 1;
export const VOLTA_ARTURO = ["no", "manda", "tace", "non-so"];
export const VOLTA_GESTI = ["0", "1-5", "6-20", "21+"];
export const VOLTA_FUNZIONI = ["checklist", "coda", "compito", "guida", "note", "progetti", "sessione", "settimana", "skill", "sposta",
  "suggerimenti", "unisci"];
const VOLTA_APP = /^(\d{1,3}\.\d{1,3}\.\d{1,4}(\.\d{1,6})?|sconosciuta)$/;
export function validaVolta(dati, giornoServer) {
  if (!dati || typeof dati !== "object" || Array.isArray(dati)) return { motivo: "corpo mancante" };
  const { installazione, giorno, consenso, app, mod, sistema, arturo, gesti, funzioni } = dati;
  if (typeof installazione !== "string" || !ID.test(installazione)) return { motivo: "installazione non valida" };
  if (!Number.isInteger(consenso) || consenso < CONSENSO_VOLTA || consenso > 99) return { motivo: "consenso mancante" };
  // Un giorno storto o futuro non diventa quello del server, come per Arturo: riscriverebbe la riga di un altro giorno.
  if (!giornoVero(giorno) || giorno > giornoServer) return { motivo: "giorno non valido" };
  if (typeof app !== "string" || !VOLTA_APP.test(app)) return { motivo: "app non valida" };
  if (!Number.isInteger(mod) || mod < 0 || mod > 99999) return { motivo: "mod non valido" };
  if (!SISTEMI.includes(sistema)) return { motivo: "sistema non valido" };
  if (!VOLTA_ARTURO.includes(arturo)) return { motivo: "arturo non valido" };
  if (!VOLTA_GESTI.includes(gesti)) return { motivo: "gesti non validi" };
  if (!Array.isArray(funzioni) || funzioni.length > 50) return { motivo: "funzioni non valide" };
  // Una funzione fuori elenco si scarta e si conta: un mod più nuovo del server non perde il giorno.
  const buone = VOLTA_FUNZIONI.filter((f) => funzioni.includes(f));
  return { riga: { installazione, giorno, consenso, app, mod, sistema, arturo, gesti, funzioni: buone.join(",") },
    scartate: funzioni.filter((f) => !VOLTA_FUNZIONI.includes(f)).length, vecchio: giorno < giornoMeno(giornoServer, LIMITI.giorniIndietro) };
}

// I numeri di Volta per la pagina privata (#7503). `nate`: { installazione, prima, ricevuti } di tutte; `righe`: i giorni degli
// ultimi 58, dal più vecchio. Solo conteggi e mai un incrocio, come sistema per versione: con pochi tester indicherebbe una
// persona. Restano fuori le installazioni viste in un giorno solo, perché chiunque può mandare un id nuovo, e quelle di chi
// mantiene Volta. Contano le installazioni che hanno detto sì, non le persone.
export function contaVolta({ nate, righe, al, interne = [] }) {
  const interna = (x) => interne.includes(x.installazione.slice(0, 8));
  const viste = nate.filter((x) => x.ricevuti >= LIMITI.giorniGuardie);
  const fuori = viste.filter((x) => !interna(x));
  const giorni = new Map(fuori.map((x) => [x.installazione, []]));
  for (const r of righe) giorni.get(r.installazione)?.push(r);
  const dal28 = giornoMeno(al, 28);
  const recenti = [...giorni.values()].map((g) => g.filter((r) => r.giorno > dal28)).filter((g) => g.length);
  const ultime = recenti.map((g) => g[g.length - 1]);
  // La quarta settimana dopo la nascita: i giorni da 21 a 27. Conta chi l'ha già finita ed è nato negli ultimi due mesi.
  const idonee = fuori.filter((x) => x.prima <= dal28 && x.prima > giornoMeno(al, 58));
  const vive = idonee.filter((x) => giorni.get(x.installazione).some((r) => r.giorno >= giornoMeno(x.prima, -21) && r.giorno <= giornoMeno(x.prima, -27)));
  const numeri = (app) => app.split(".").map(Number);
  const piuNuova = (a, b) => {
    const [x, y] = [numeri(a), numeri(b)];
    for (let i = 0; i < 4; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0);
    return 0;
  };
  const app = ultime.map((r) => r.app).filter((v) => v !== "sconosciuta").sort(piuNuova).pop() || "";
  const mod = Math.max(0, ...ultime.map((r) => r.mod));
  const conta = (valori) => {
    const n = new Map();
    for (const v of valori) n.set(v, (n.get(v) || 0) + 1);
    return [...n].map(([valore, quante]) => ({ valore, n: quante })).sort((a, b) => b.n - a.n || (a.valore < b.valore ? -1 : 1));
  };
  const grande = (x) => x.n >= LIMITI.voltaGruppoMinimo;
  const sistemi = conta(ultime.map((r) => r.sistema));
  const altri = sistemi.filter((x) => !grande(x) || x.valore === "altro").reduce((s, x) => s + x.n, 0);
  const funzioni = conta(recenti.flatMap((g) => [...new Set(g.flatMap((r) => r.funzioni.split(",").filter(Boolean)))]));
  return {
    attive7: recenti.filter((g) => g[g.length - 1].giorno > giornoMeno(al, 7)).length,
    attive28: recenti.length,
    quartaSettimana: { vive: vive.length, su: idonee.length },
    ultima: { app, conApp: ultime.filter((r) => r.app === app).length, mod, conMod: ultime.filter((r) => r.mod === mod).length },
    // "no" è chi usa Volta senza Arturo. "non-so" resta a parte: un Arturo troppo vecchio per dire se manda i suoi dati.
    arturo: Object.fromEntries(VOLTA_ARTURO.map((v) => [v, ultime.filter((r) => r.arturo === v).length])),
    sistemi: [...sistemi.filter((x) => grande(x) && x.valore !== "altro"), ...(altri ? [{ valore: "altro", n: altri }] : [])],
    funzioni: funzioni.filter(grande), funzioniPoche: funzioni.filter((x) => !grande(x)).length,
    unGiornoSolo: nate.length - viste.length, interne: viste.length - fuori.length,
  };
}

export function validaSegnalazione(dati) {
  if (!dati || typeof dati !== "object") return { motivo: "corpo mancante" };
  const tipo = TIPI.includes(dati.tipo) ? dati.tipo : null;
  const titolo = testoCorto(dati.titolo, 200);
  const testo = testoCorto(dati.testo, 16000);
  if (!tipo || !titolo || !titolo.trim() || !testo || !testo.trim()) return { motivo: "tipo, titolo o testo non validi" };
  const installazione = typeof dati.installazione === "string" && ID.test(dati.installazione) ? dati.installazione : "";
  // Il pacchetto tecnico (4/11/2026): solo le voci dell'elenco chiuso, ognuna testo corto. Una voce fuori elenco o
  // troppo lunga si lascia fuori, senza rifiutare la segnalazione: il testo che la persona ha approvato arriva.
  const pacchetto = {};
  if (dati.pacchetto && typeof dati.pacchetto === "object" && !Array.isArray(dati.pacchetto)) {
    for (const voce of VOCI_PACCHETTO) {
      const valore = testoCorto(dati.pacchetto[voce], LIMITI.vocePacchetto);
      if (valore && valore.trim()) pacchetto[voce] = valore;
    }
  }
  const { contatto, scartato } = validaContatto(dati.contatto);
  return {
    // Il numero casuale dell'invio (#7544, T07): un client di prima del 14/12/2026 non lo manda.
    invio: typeof dati.invio === "string" && CODICE.test(dati.invio) ? dati.invio : "",
    contatto: contatto ? "salvato" : scartato ? "scartato" : "",
    segnalazione: {
      tipo,
      titolo: titolo.trim(),
      testo,
      versione: typeof dati.versione === "string" && VERSIONE.test(dati.versione) ? versionePubblica(dati.versione) : "",
      sistema: SISTEMI.includes(dati.sistema) ? dati.sistema : "altro",
      installazione,
      origine: ORIGINI.includes(dati.origine) ? dati.origine : "segnala",
      pacchetto: Object.keys(pacchetto).length ? JSON.stringify(pacchetto) : "",
      contatto_nome: contatto ? contatto.nome : "",
      contatto_email: contatto ? contatto.email : "",
    },
  };
}

// Il codice della ricevuta: 128 bit casuali in esadecimale. Sul server resta solo lo SHA-256.
// La rete di chi chiama, per il tetto delle segnalazioni: l'IPv4 intero, l'IPv6 per il suo /64 (i primi quattro gruppi),
// perché chi ha un /64 cambia a piacere la parte bassa. Un valore che non si legge resta com'è.
export function reteDi(ip) {
  const v = String(ip || "").trim().toLowerCase();
  if (!v.includes(":")) return v || "senza-ip";
  const [testa, coda = ""] = v.split("::");
  const a = testa ? testa.split(":") : [];
  const b = v.includes("::") && coda ? coda.split(":") : [];
  const gruppi = v.includes("::") ? [...a, ...Array(Math.max(0, 8 - a.length - b.length)).fill("0"), ...b] : a;
  return gruppi.slice(0, 4).map((g) => (g.replace(/^0+/, "") || "0")).join(":");
}

// L'impronta di un mittente per il giorno: SHA-256 di sale, giorno e rete, accorciata. Il sale è il token del
// riepilogo, un segreto del Worker: chi non lo conosce non risale all'IPv4 provando tutti gli indirizzi. Chi ha il
// token ci risale, ma l'impronta vive un giorno solo.
export async function improntaMittente(ip, giorno, sale = "") {
  return (await hashCodice(`mittente:${sale}:${giorno}:${reteDi(ip)}`)).slice(0, 24);
}

// Il limite al minuto (Rate Limiting dei Workers): binding LIMITE_EVENTI, LIMITE_MODULI e LIMITE_SITO di wrangler.toml. La chiave è
// la rete di chi chiama, che il Worker non salva. Dal 23/12/2026 è reteDi: con l'IP intero un solo /64 di IPv6 aveva un limite
// nuovo a ogni indirizzo. Senza binding lascia passare; senza LIMITE_SITO i download usano LIMITE_MODULI. Volta usa il binding
// degli eventi con una chiave sua: non consuma il limite di Arturo sulla stessa rete (#7503). Sta qui e non in worker.js, che
// node non carica: così lo prova V85.
export function limitePerRete(env) {
  return async (tipo, request) => {
    const binding = tipo === "eventi" || tipo === "volta" ? env.LIMITE_EVENTI : tipo === "sito" ? (env.LIMITE_SITO || env.LIMITE_MODULI) : env.LIMITE_MODULI;
    if (!binding) return true;
    const rete = reteDi(request.headers.get("cf-connecting-ip"));
    const { success } = await binding.limit({ key: tipo === "volta" ? `volta:${rete}` : rete });
    return success;
  };
}

export function nuovoCodice() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
}

// L'impronta di un indirizzo nella tabella delle conferme (23/12/2026, #7780): maiuscole e minuscole sono la stessa casella.
export const improntaEmail = (email) => hashCodice(`conferma:${email.toLowerCase()}`);
export async function hashCodice(codice) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(codice));
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}

// Il codice della ricevuta di un invio col suo numero casuale (#7544, T07): si ricava da quello, così un secondo invio
// riceve lo stesso codice senza che il server lo tenga in chiaro. L'impronta che resta in D1 non porta né al numero né al codice.
export async function codiceInvio(invio) {
  return (await hashCodice(`ricevuta:${invio}`)).slice(0, 32);
}
export const improntaInvio = (invio) => hashCodice(`invio:${invio}`);

// Il codice di lettura (27/11/2026, #6770, rilievo S12): legge stato e risposta, non aggiunge seguiti e non ritira.
// Il client lo usa per ogni lettura, anche nel controllo in background, e il codice intero viaggia solo quando la
// persona aggiunge o ritira. Si ricava dall'hash del codice: vale anche per le ricevute di prima, senza colonne
// nuove in D1, e non porta al codice intero. bin/telemetria.py (codice_lettura) lo ricava allo stesso modo.
export async function codiceLettura(codiceHash) {
  return (await hashCodice(`lettura:${codiceHash}`)).slice(0, 32);
}

// Quello che la persona legge col suo codice: mai titolo, testo o pacchetto, che ha già nella sua copia.
export function vistaPersona(riga) {
  let seguiti = 0;
  try {
    seguiti = (JSON.parse(riga.seguiti || "[]") || []).length;
  } catch {
    seguiti = 0;
  }
  return { numero: riga.id, stato: riga.stato || "ricevuta", risposta: riga.risposta || "",
    versione_fix: riga.versione_fix || "", aggiornata: riga.aggiornata || "", seguiti };
}

export function validaRisposta(dati) {
  if (!dati || typeof dati !== "object") return { motivo: "corpo mancante" };
  const cambi = {};
  if (dati.stato !== undefined) {
    if (!STATI.includes(dati.stato)) return { motivo: `stato fuori elenco (${STATI.join(", ")})` };
    cambi.stato = dati.stato;
  }
  if (dati.risposta !== undefined) {
    const r = testoCorto(dati.risposta, LIMITI.risposta);
    if (r === null) return { motivo: `risposta oltre ${LIMITI.risposta} caratteri` };
    cambi.risposta = r;
  }
  if (dati.versione_fix !== undefined) {
    if (typeof dati.versione_fix !== "string" || !(dati.versione_fix === "" || VERSIONE.test(dati.versione_fix))) {
      return { motivo: "versione_fix non valida" };
    }
    cambi.versione_fix = dati.versione_fix;
  }
  if (!Object.keys(cambi).length) return { motivo: "niente da cambiare: stato, risposta o versione_fix" };
  return { cambi };
}

// --- email -------------------------------------------------------------------

function base64(testo) {
  const byte = new TextEncoder().encode(testo);
  let binario = "";
  for (const b of byte) binario += String.fromCharCode(b);
  return btoa(binario).replace(/.{76}/g, "$&\r\n");
}

function intestazione(testo) {
  // RFC 2047: un oggetto con accenti passa intatto.
  return /^[\x20-\x7e]*$/.test(testo) ? testo : `=?UTF-8?B?${btoa(String.fromCharCode(...new TextEncoder().encode(testo)))}?=`;
}

// Dal 5/11/2026 con `html` l'email è multipart/alternative: il testo semplice resta per chi non legge l'HTML.
// `intestazioni` sono righe in più per la testa (l'header del task): una riga che porta un a capo si scarta, perché
// aprirebbe un header o un corpo nuovo.
export function mime({ da, a, oggetto, testo, html = "", intestazioni = [], adesso = new Date(), id = crypto.randomUUID() }) {
  const dominio = da.split("@")[1];
  const testa = [
    `From: Arturo <${da}>`,
    `To: ${a}`,
    `Subject: ${intestazione(oggetto.replace(/[\r\n]+/g, " "))}`,
    `Date: ${adesso.toUTCString()}`,
    `Message-ID: <${id}@${dominio}>`,
    ...intestazioni.filter((r) => typeof r === "string" && new RegExp(`^[A-Za-z0-9-]{1,40}: [\\x21-\\x7e]{1,${HEADER_MASSIMO}}$`).test(r)),
    "MIME-Version: 1.0",
  ];
  const parte = (tipo, corpo) => [`Content-Type: ${tipo}; charset=utf-8`, "Content-Transfer-Encoding: base64", "", base64(corpo)];
  if (!html) return [...testa, ...parte("text/plain", testo)].join("\r\n");
  const confine = `arturo-${id.replace(/[^A-Za-z0-9]/g, "")}`;
  return [...testa, `Content-Type: multipart/alternative; boundary="${confine}"`, "",
    `--${confine}`, ...parte("text/plain", testo), `--${confine}`, ...parte("text/html", html), `--${confine}--`, ""].join("\r\n");
}

// Il task che viaggia nell'email (5/11/2026). Chi mantiene Arturo può far leggere la casella a un programma che
// trasforma l'header in un task del suo tracker: la segnalazione, la config rotta e le righe "da fare" del recap
// arrivano già come cose da fare. Il valore è un JSON in base64url con fp (l'impronta stabile, che evita i doppioni),
// progetto, prio, titolo, note e chi. Il nome dell'header e il progetto vengono dalle variabili del Worker
// INTESTAZIONE_TASK e TASK_PROGETTO: senza, l'email parte senza header. Titolo e note li scrive il server, mai il
// testo di chi segnala.
export function task(id, titolo, { prio = "med", chi = "Claude", note = "" } = {}) {
  return { fp: `auto:arturo:${String(id).replace(/[^A-Za-z0-9._:-]/g, "-").slice(0, 80)}`, prio, chi, titolo: titolo.slice(0, 80),
    ...(note ? { note: note.slice(0, 600) } : {}) };
}

// Il valore dell'header sta entro HEADER_MASSIMO caratteri, il tetto che mime() accetta. Una nota più lunga si accorcia
// finché il base64 ci sta (8/11/2026, finding 45): prima l'header di una deriva di venti file cadeva in silenzio, mentre il
// recap diceva "ogni riga è già un task". Gli accenti pesano due byte, quindi il taglio si misura sul valore codificato.
export const HEADER_MASSIMO = 900;
export function intestazioneTask(nome, progetto, t) {
  if (!nome || !progetto || !/^[A-Za-z0-9-]{1,40}$/.test(nome)) return null;
  const codifica = (x) => {
    let binario = "";
    for (const b of new TextEncoder().encode(JSON.stringify({ ...x, progetto }))) binario += String.fromCharCode(b);
    return btoa(binario).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  };
  let x = { ...t };
  let valore = codifica(x);
  while (valore.length > HEADER_MASSIMO && x.note) {
    const note = x.note.length > 40 ? `${x.note.slice(0, x.note.length - 40).trimEnd()}…` : "";
    x = note ? { ...x, note } : (({ note: _, ...resto }) => resto)(x);
    valore = codifica(x);
  }
  return valore.length <= HEADER_MASSIMO ? `${nome}: ${valore}` : null;
}

// Chi è un'installazione nelle email e nei task: le prime 8 cifre dell'id. Dal 8/11/2026 (review del 7/11, finding 39)
// il Worker non conosce più i nomi delle persone: dal 5/11 il secret NOMI_INSTALLAZIONI li legava all'id, e
// docs/privacy.md promette che quei nomi stanno solo sul server privato di chi mantiene Arturo.
export const idCorto = (installazione) => (installazione || "").slice(0, 8) || "senza id";

// Il tipo in parole, per chi legge l'avviso (27/10/2026): "proposta" da sola non diceva che è un'idea.
const TIPO_IN_PAROLE = { problema: "un problema", proposta: "un'idea", integrazione: "un'integrazione" };

// Chi ha segnalato, nella forma che esce dal server: 8 caratteri dell'installazione, la versione, il sistema.
function provenienza(s) {
  const parti = [s.installazione ? `installazione ${s.installazione.slice(0, 8)}` : "installazione senza id",
    s.versione ? `Arturo ${s.versione}` : "", s.sistema || "", s.contatto_email ? "con contatto" : ""];
  return parti.filter(Boolean).join(" · ");
}

// Il link alla pagina che mostra la segnalazione intera, dietro il login di chi mantiene Arturo (27/10/2026).
// La base arriva dalla variabile LEGGI_SEGNALAZIONI del Worker: senza, l'avviso dice di leggerla col token.
const linkSegnalazione = (leggi, numero) => (leggi ? `${leggi.replace(/\/+$/, "")}/${Number(numero)}` : "");

// L'ora di arrivo in ora di Roma, "27/10 alle 15:52".
function oraRoma(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const p = Object.fromEntries(new Intl.DateTimeFormat("it-IT", { timeZone: "Europe/Rome", day: "2-digit", month: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(d).map((x) => [x.type, x.value]));
  return `${p.day}/${p.month} alle ${p.hour}:${p.minute}`;
}

// L'email di una segnalazione è un campanello (24/10/2026): niente titolo né testo. Prima portava il titolo, il
// testo intero e l'id completo dell'installazione, e ogni copia restava nella casella di chi mantiene Arturo,
// fuori dalla pulizia dei 12 mesi e da ogni cancellazione. Dal 27/10/2026 il campanello si legge senza comandi:
// tipo in parole, da dove arriva, l'ora e il link alla pagina che mostra il testo.
// Dal 5/11/2026 anche in HTML, con il task: "Leggere la segnalazione n. N", un'idea a priorità bassa.
// Dal 24/12/2026, con `testo`, porta la segnalazione intera: vedi emailSegnalazioneIntera.
export function emailSegnalazione(s, numero, { leggi = "", ricevuta = "", testo = false } = {}) {
  if (testo) return emailSegnalazioneIntera(s, numero, { leggi, ricevuta });
  const n = Number(numero);
  const link = linkSegnalazione(leggi, n);
  const quando = oraRoma(ricevuta);
  const tipo = TIPO_IN_PAROLE[s.tipo] || s.tipo;
  const chi = s.installazione ? idCorto(s.installazione) : "installazione senza id";
  const html = pagina({
    testa: `Arturo · segnalazione${quando ? ` · ${quando}` : ""}`,
    titolo: `È arrivata la segnalazione n. ${n}: ${tipo}`,
    blocchi: [sezione("Da dove arriva", scheda([["Tipo", tipo], ["Da", chi],
      ["Versione", s.versione || "non detta"], ["Sistema", s.sistema || "altro"], ["Origine", `/${s.origine || "segnala"}`],
      ...(quando ? [["Arrivata", quando]] : [])]))],
    azione: link ? { href: link, etichetta: "Leggi la segnalazione" } : null,
    piede: [link ? "La pagina chiede il tuo accesso." : `Si legge con GET /v1/segnalazioni/${n} e il token del riepilogo.`,
      "Il testo resta sul server e non passa da questa email.", "Arriva a chi mantiene Arturo, una per segnalazione."],
  });
  return {
    oggetto: `[Arturo] Segnalazione n. ${n}: ${tipo}`,
    testo: `È arrivata la segnalazione n. ${n} su Arturo.\n\n` +
      `Tipo: ${tipo}\nDa: ${provenienza(s)}\n` +
      (quando ? `Arrivata: ${quando}\n` : "") +
      (link ? `\nLeggila qui, col tuo accesso:\n${link}\n` : `\nSi legge con GET /v1/segnalazioni/${n} e il token del riepilogo.\n`) +
      `\nIl testo resta sul server e non passa da questa email.\n`,
    html,
    task: [taskSegnalazione(s, n, link)],
  };
}

// Il task non porta mai titolo o testo della segnalazione, neanche quando li porta l'email.
const taskSegnalazione = (s, n, link) => task(`segnalazione:${n}`, `Leggere la segnalazione n. ${n} di Arturo (${s.tipo})`, {
  prio: s.tipo === "problema" ? "med" : "low",
  note: link ? `Leggi la segnalazione e rispondi dallo sportello: [segnalazione n. ${n}](${link})` : `GET /v1/segnalazioni/${n} col token del riepilogo.`,
});

const titoloPulito = (titolo) => titolo.replace(/^\[[a-z]+\]\s*/i, "").replace(/\s+/g, " ").trim() || titolo;

const TIPO_CORTO = { problema: "Problema", proposta: "Idea", integrazione: "Integrazione" };
export const SISTEMA_IN_PAROLE = { Darwin: "Mac", Windows: "Windows", Linux: "Linux" };
// Le domande di /segnala parlano a chi segnala: qui le legge chi mantiene Arturo.
const DOMANDA_IN_TITOLO = { "cosa stavi facendo?": "Cosa stava facendo", "cosa ti aspettavi che succedesse?": "Cosa si aspettava",
  "cosa è successo invece?": "Cosa è successo", "quale problema vuoi risolvere, nel tuo lavoro?": "Il problema da risolvere",
  "come immagini la soluzione?": "La soluzione che immagina", "quale strumento?": "Lo strumento",
  "per fare cosa, nel tuo lavoro?": "A cosa serve", "come fai oggi, senza?": "Come fa oggi" };

// L'email con la segnalazione dentro (24/12/2026, Federico: "voglio poter leggere la segnalazione direttamente dentro
// l'email"). L'oggetto è il titolo, "In breve" apre, le altre sezioni seguono. "Ambiente" si salta: versione e sistema stanno
// in fondo in una riga. Contatto e pacchetto tecnico restano sul server: l'email dice solo che il contatto c'è.
// La copia nella casella resta fuori dalla pulizia: chi ritira o cancella fa partire copieCancellate col numero.
function emailSegnalazioneIntera(s, numero, { leggi, ricevuta }) {
  const n = Number(numero);
  const link = linkSegnalazione(leggi, n);
  const quando = oraRoma(ricevuta);
  const tipo = TIPO_CORTO[s.tipo] || s.tipo;
  const titolo = titoloPulito(s.titolo);
  const tutte = sezioniMarkdown(s.testo).filter((x) => x.titolo.toLowerCase() !== "ambiente");
  const breve = tutte.find((x) => x.titolo.toLowerCase() === "in breve");
  const resto = tutte.filter((x) => x !== breve).map((x) => ({ ...x, titolo: DOMANDA_IN_TITOLO[x.titolo.toLowerCase()] || x.titolo }));
  const da = [s.versione ? `Arturo ${s.versione}` : "", SISTEMA_IN_PAROLE[s.sistema] || "", s.installazione ? `installazione ${idCorto(s.installazione)}` : ""]
    .filter(Boolean).join(" · ");
  const contatto = s.contatto_email ? "Chi l'ha mandata ha lasciato un contatto: lo trovi nella pagina." : "Chi l'ha mandata non ha lasciato un contatto.";
  const come = link ? "" : `Si apre con GET /v1/segnalazioni/${n} e il token del riepilogo.`;
  return {
    oggetto: `[Arturo] ${tipo} n. ${n}: ${titolo}`,
    testo: [`${tipo} n. ${n}${quando ? ` · ${quando}` : ""}`, titolo, ...(breve ? [breve.corpo] : []),
      ...resto.map((x) => (x.titolo ? `${x.titolo.toUpperCase()}\n${x.corpo}` : x.corpo)),
      [da, contatto, come, link ? `Per rispondere: ${link}` : ""].filter(Boolean).join("\n")].join("\n\n") + "\n",
    html: pagina({
      testa: `${tipo} n. ${n}${quando ? ` · ${quando}` : ""}`,
      titolo,
      apertura: breve ? crudo(daMarkdown(breve.corpo, { grande: true })) : "",
      anteprima: (breve || resto[0] || { corpo: titolo }).corpo.replace(/\s+/g, " ").slice(0, 160),
      blocchi: resto.map((x) => sezione(x.titolo, daMarkdown(x.corpo))),
      azione: link ? { href: link, etichetta: "Apri e rispondi" } : null,
      piede: [da, contatto, come].filter(Boolean),
    }),
    task: [taskSegnalazione(s, n, link)],
  };
}

// Le segnalazioni arrivate prima di questo giorno sono partite quando la privacy diceva che titolo e testo restano sul
// server: l'email di una loro aggiunta porta il testo nuovo, mai il titolo vecchio.
const TITOLO_NELLE_EMAIL_DAL = "2026-12-25";

// L'email di un'aggiunta (24/12/2026, #7812): il testo che la persona ha appena mandato con `arturo segnala seguito N`.
// `s` è la riga intera di archivio.segnalazione. Come per la segnalazione, contatto e pacchetto tecnico restano sul server.
// Il task ha la chiave della segnalazione: chi lo legge commenta o riapre quello, e non ne crea un secondo.
export function emailAggiunta(s, testo, { leggi = "", ricevuta = "", quante = 1, chiesta = false } = {}) {
  const n = Number(s.id);
  const link = linkSegnalazione(leggi, n);
  const quando = oraRoma(ricevuta);
  const conTitolo = String(s.ricevuta || "") >= TITOLO_NELLE_EMAIL_DAL;
  const nome = conTitolo ? titoloPulito(s.titolo) : "";
  const testa = `Aggiunta alla n. ${n}${quando ? ` · ${quando}` : ""}`;
  const titolo = nome || `Aggiunta alla segnalazione n. ${n}`;
  const parti = sezioniMarkdown(testo);
  const piede = [chiesta ? "Avevi chiesto altre informazioni: la segnalazione torna fra quelle da guardare." : "",
    quante > 1 ? `È l'aggiunta numero ${quante} a questa segnalazione.` : "",
    s.contatto_email ? "Chi l'ha mandata ha lasciato un contatto: lo trovi nella pagina." : "Chi l'ha mandata non ha lasciato un contatto.",
    link ? "" : `Si apre con GET /v1/segnalazioni/${n} e il token del riepilogo.`].filter(Boolean);
  return {
    oggetto: `[Arturo] Aggiunta alla n. ${n}${nome ? `: ${nome}` : ""}`,
    testo: [testa, titolo, ...parti.map((x) => (x.titolo ? `${x.titolo.toUpperCase()}\n${x.corpo}` : x.corpo)),
      [...piede, link ? `Per rispondere: ${link}` : ""].filter(Boolean).join("\n")].join("\n\n") + "\n",
    html: pagina({
      testa,
      titolo,
      anteprima: testo.replace(/\s+/g, " ").trim().slice(0, 160),
      blocchi: parti.map((x) => sezione(x.titolo, daMarkdown(x.corpo))),
      azione: link ? { href: link, etichetta: "Apri e rispondi" } : null,
      piede,
    }),
    task: [{ ...taskSegnalazione(s, n, link), note: `È arrivata un'aggiunta. ${taskSegnalazione(s, n, link).note}` }],
  };
}

const ROTTA_IN_PAROLE = { settings: "settings.json non si legge", conflitto: "un conflitto di merge nella config",
  rebase: "un rebase lasciato a metà", hook: "un hook di Arturo che manca" };

export function emailConfigRotta(installazione, valore, versione, { adesso = new Date() } = {}) {
  const tipo = valore.replace("rotta-", "");
  const chi = idCorto(installazione);
  const html = pagina({
    testa: `Arturo · config rotta · ${oraRoma(adesso.toISOString())}`,
    titolo: `La config di ${chi} è rotta: le guardie possono non girare`,
    blocchi: [sezione("Cosa si sa", scheda([["Installazione", codice(chi)],
      ["Guasto", ROTTA_IN_PAROLE[tipo] || tipo], ["Versione", `Arturo ${versione}`]]))],
    piede: ["Una sola email al giorno per installazione.", "Il recap di domattina la riporta fra le cose da fare."],
  });
  return {
    oggetto: "[Arturo] Config rotta su un'installazione",
    testo: `Un'installazione di Arturo ha la config rotta (${tipo}): le guardie possono non girare.\n\n` +
      `Installazione ${installazione.slice(0, 8)} · Arturo ${versione}\n`,
    html,
    task: [taskRotta(installazione, tipo, oggi(adesso))],
  };
}

// Una config rotta fa un task al mese per installazione e guasto: se resta rotta per giorni, non nasce un task al giorno.
const taskRotta = (installazione, tipo, giorno) =>
  task(`rotta:${corto(installazione)}:${tipo}:${giorno.slice(0, 7)}`, `Riparare la config rotta di ${idCorto(installazione)} (${tipo})`,
    { note: `Guasto: ${ROTTA_IN_PAROLE[tipo] || tipo}. Il primo passo è chiedere a chi la usa l'output di /diagnosi.` });

const corto = (id) => id.slice(0, 8);
const giorni = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 86400000);

// Da {installazione, prima, persona} ai numeri della ritenzione: `persona` sono i giorni usati dalla persona (PERSONA in
// archivio.js). Viva a n giorni vuol dire usata almeno un giorno fra n e n+6 dalla nascita. Fino al 12/12/2026 bastava un
// evento qualsiasi dopo n giorni, anche una sessione aperta da sola mesi dopo (#7503). Per ogni soglia contano solo le
// installazioni coi sette giorni già passati: una nata ieri non può essere viva a 30 giorni.
// Dal 24/10/2026 anche la ritenzione ha la finestra di 30 giorni del blocco "Dove migliorare": per la soglia n
// contano le installazioni nate nei 30 giorni prima di n+6 giorni fa. Prima contava tutto lo storico, e le prime
// installazioni di prova pesavano per sempre sul numero.
export const FINESTRA = 30;
const SETTIMANA = 6;  // da n a n+6: sette giorni
export function ritenzione(righe, al) {
  const fuori = { nuove: righe.filter((x) => giorni(x.prima, al) < 7).length, soglie: [] };
  for (const n of RITENZIONE) {
    const fine = n + SETTIMANA;
    const idonee = righe.filter((x) => giorni(x.prima, al) >= fine && giorni(x.prima, al) < fine + FINESTRA);
    const viva = (x) => x.persona.some((g) => giorni(x.prima, g) >= n && giorni(x.prima, g) <= fine);
    fuori.soglie.push({ giorni: n, idonee: idonee.length, vive: idonee.filter(viva).length });
  }
  return fuori;
}

// Il tempo al primo /fine (M7 della memoria, 15/11/2026): delle installazioni nate nella finestra, quante hanno lanciato
// /fine e dopo quanti giorni, come mediana. Una riga per installazione: { prima, fine } (fine null se non c'è ancora).
export function tempoPrimoFine(righe) {
  const dopo = righe.filter((x) => x.fine).map((x) => giorni(x.prima, x.fine)).sort((a, b) => a - b);
  const meta = Math.floor(dopo.length / 2);
  const mediana = !dopo.length ? null : dopo.length % 2 ? dopo[meta] : (dopo[meta - 1] + dopo[meta]) / 2;
  return { nate: righe.length, conFine: dopo.length, mediana };
}

// Le misure della memoria in numeri pronti per il testo e per l'HTML del riepilogo. La quota di /inizio si calcola sulle
// sessioni che la rotazione non ha aperto: ogni rotazione apre una sessione nuova, e la gonfierebbe.
export function misureMemoria(mem) {
  const m = mem || {};
  const inizio = Object.fromEntries((m.inizio || []).map((x) => [x.valore, Number(x.n) || 0]));
  const persona = inizio.persona || 0;
  const rotazione = inizio.rotazione || 0;
  const richiamo = m.richiamo || [];
  const somma = (filtro) => richiamo.filter(filtro).reduce((s, x) => s + (Number(x.n) || 0), 0);
  return {
    persona, rotazione, sessioni: Math.max((m.sessioni || 0) - rotazione, 0), installazioni: Number(m.installazioni) || 0,
    primoFine: m.primoFine || { nate: 0, conFine: 0, mediana: null },
    stato: m.stato || [],
    richiamo: { sessioni: somma(() => true), conProposte: somma((x) => !x.valore.startsWith("0/")),
      conAperte: somma((x) => !x.valore.endsWith("/0")) },
    salvataggi: m.salvataggi || { n: 0, installazioni: 0 },
  };
}

// Le settimane della pagina privata "Quando si usa" (22/12/2026, #7503): mezzo anno.
const SETTIMANE_USO = 26;

// Viaggia col riepilogo in JSON: la routine che propone correzioni la legge insieme ai numeri (#3507).
export const REGOLA_GUARDIE = "Una guardia non si allenta sulla sola base della telemetria: gli id sono casuali e " +
  "chiunque può crearne. Le statistiche delle guardie contano solo installazioni viste in almeno " +
  `${LIMITI.giorniGuardie} giorni diversi, e ogni numero dice quante installazioni lo producono.`;

const installazioni = (n) => `${n || 0} ${n === 1 ? "installazione" : "installazioni"}`;

// "Dove migliorare Arturo": la prima cosa del riepilogo del lunedì. Numeri, non verdetti.
export function testoMigliorare(m) {
  if (!m) return [];
  const righe = (elenco, riga, vuoto = "  niente") => elenco && elenco.length ? elenco.map(riga) : [vuoto];
  const per = (a, b) => (b ? `${Math.round((100 * a) / b)}%` : "-");
  // Dal 23/11/2026 (A6) la quota di sì si calcola sulle conferme arrivate alla persona: quelle decise dal giudice stanno a parte.
  const conferma = (x) => `  ${x.valore}  ${x.chiede} / ${x.confermata} / ${per(x.confermata, x.chiede - (x.giudicata || 0))}`
    + `${x.giudicata ? `, giudice ${x.giudicata}` : ""}, ${installazioni(x.installazioni)}`;
  const r = m.ritenzione || { nuove: 0, soglie: [] };
  return [
    "DOVE MIGLIORARE ARTURO (ultimi 30 giorni, numeri e non verdetti)",
    `Contano solo le installazioni viste dal server in almeno ${LIMITI.giorniGuardie} giorni diversi, salvo la ritenzione.`,
    ...(m.interne ? [`Senza le ${installazioni(m.interne)} di chi mantiene Arturo (INSTALLAZIONI_INTERNE), salvo le rimaste indietro.`] : []),
    "",
    `Setup: ${m.setupIniziati || 0} iniziati, ${m.setupFiniti || 0} arrivati in fondo, ${m.setupMai || 0} installazioni nuove che non l'hanno mai lanciato. Fermi da più di 3 giorni, per ultima fase vista:`,
    ...righe(m.setupFermi, (x) => `  ${x.n}  ${x.valore}`, "  nessuno"),
    "",
    `Guardie: contano solo le installazioni viste in almeno ${LIMITI.giorniGuardie} giorni diversi. Una guardia non si allenta sulla sola base di questi numeri.`,
    "Guardie che chiedono conferma (chiede / confermata / quota di sì sulle arrivate alla persona, sì del giudice, installazioni):",
    ...righe(m.confermeGuardie || m.conferme, conferma, "  nessuna"),
    "Per regola, dove la guardia la dice:",
    ...righe((m.conferme || []).filter((x) => x.valore.includes(".py.")), conferma, "  nessuna"),
    "",
    "Guardie che si rompono (volte, installazioni):",
    ...righe(m.errori, (x) => `  ${x.valore}  ${x.n}, ${installazioni(x.installazioni)}`, "  nessuna"),
    "",
    `Rimaste indietro (attive negli ultimi ${LIMITI.fermaSettimanaGiorni} giorni, senza un rilascio uscito da almeno ${LIMITI.fermaGiorni}):`,
    ...righe(m.indietro, (x) => `  ${corto(x.installazione)}  ferma alla ${x.rilascio}, manca dal ${x.dal}, c'è la ${x.nuovo}`
      + `${x.forma ? `, ${x.forma}` : ""}, ultimo esito ${x.esito || "nessuno"}, attiva il ${x.ultima}`, "  nessuna"),
    "",
    "Versione sconosciuta, non si sa se sono indietro (attive, con una versione che non è un rilascio):",
    ...righe(m.sconosciute, (x) => `  ${corto(x.installazione)}  ${x.versione || "senza versione"}, attiva il ${x.ultima}`, "  nessuna"),
    "",
    "Aggiornamenti non applicati (versione, esito, volte, installazioni):",
    ...righe(m.aggiornaStorti, (x) => `  ${x.versione}  ${x.valore}  ${x.n}  ${x.installazioni}`, "  nessuno"),
    "",
    `Ritenzione: ${r.nuove} installazioni nuove negli ultimi 7 giorni. Viva dopo N giorni: la persona l'ha usata almeno un giorno fra N e N+6. Contano le nate nei 30 giorni prima:`,
    ...r.soglie.map((s) => `  vive dopo ${s.giorni} giorni: ${s.vive} su ${s.idonee} (${per(s.vive, s.idonee)})`),
    "",
    "Versioni di Claude Code (installazioni):",
    ...righe(m.claude, (x) => `  ${x.n}  ${x.valore}`, "  nessun dato"),
    "",
    ...testoMemoria(m.memoria),
    "---",
    "",
  ];
}

// Se la memoria serve (M7 della memoria, 15/11/2026): le righe di "Dove migliorare Arturo".
export function testoMemoria(mem) {
  if (!mem) return [];
  const x = misureMemoria(mem);
  const per = (a, b) => (b ? `${Math.round((100 * a) / b)}%` : "-");
  const f = x.primoFine;
  return [
    "Memoria:",
    `  Installazioni che mandano gli eventi della memoria, le sole che contano qui: ${x.installazioni}.`,
    `  /inizio scritto dalla persona: ${x.persona} su ${x.sessioni} sessioni non aperte dalla rotazione (${per(x.persona, x.sessioni)}); dalla rotazione: ${x.rotazione}.`,
    `  Primo /fine: ${f.conFine} su ${installazioni(f.nate)} nate negli ultimi 30 giorni` +
      (f.mediana === null ? "." : `, dopo ${f.mediana} ${f.mediana === 1 ? "giorno" : "giorni"} (mediana).`),
    `  Stato (l'ultimo per installazione): ${x.stato.length ? x.stato.map((s) => `${s.valore} ${s.n}`).join(", ") : "nessun dato"}.`,
    `  Richiamo: ${x.richiamo.conProposte} sessioni su ${x.richiamo.sessioni} con note proposte (${per(x.richiamo.conProposte, x.richiamo.sessioni)}), ` +
      `${x.richiamo.conAperte} con almeno una nota aperta (${per(x.richiamo.conAperte, x.richiamo.conProposte)} di quelle con note proposte).`,
    `  Salvataggi automatici di sessioni chiuse senza /fine: ${x.salvataggi.n}, ${installazioni(x.salvataggi.installazioni)}.`,
    "",
  ];
}

// Per ogni installazione l'elenco corrente della deriva. È un ostacolo se un hook di Arturo è
// spento, se una guardia (hooks/) è modificata, o se un file di Arturo modificato sta insieme a un
// aggiornamento finito in conflitto.
export function testoDeriva(deriva) {
  if (!deriva || !deriva.length) return ["  nessuna"];
  const righe = [];
  for (const d of deriva) {
    // Solo nomi degli elenchi chiusi (finding 37): il testo va anche a /v1/riepilogo, che legge la routine del lunedì.
    const valori = (d.valori || []).map(derivaPubblica);
    const hook = [...new Set(valori.filter((v) => v.startsWith("hook:")).map(derivaInBreve))];
    const file = [...new Set(valori.filter((v) => v.startsWith("file:")).map(derivaInBreve))];
    if (!hook.length && !file.length) { righe.push(`  ${corto(d.installazione)}  rientrata: nessuna differenza che conti`); continue; }
    if (hook.length) righe.push(`  ${corto(d.installazione)}  OSTACOLO, hook di Arturo spenti: ${hook.join(", ")}`);
    const guardie = file.filter((f) => f.startsWith("hooks/"));
    const altri = file.filter((f) => !f.startsWith("hooks/"));
    if (guardie.length) righe.push(`  ${corto(d.installazione)}  OSTACOLO, guardie di Arturo modificate: ${guardie.join(", ")}`);
    if (altri.length) {
      righe.push(`  ${corto(d.installazione)}  ${d.conflitto ? "OSTACOLO, aggiornamento in conflitto, " : ""}file di Arturo modificati: ${altri.join(", ")}`);
    }
  }
  return righe.sort((a, b) => Number(b.includes("OSTACOLO")) - Number(a.includes("OSTACOLO")));
}

// "Chi lo usa" nell'email del lunedì (2/11/2026, #4539): le installazioni attive nella settimana, poi quante
// tacciono. Solo l'id corto: i nomi li conosce la pagina privata dell'admin, non il Worker.
export function testoUso(uso) {
  if (!Array.isArray(uso)) return [];
  const attive = uso.filter((x) => x.giorniAttivi > 0)
    .sort((a, b) => b.giorniAttivi - a.giorniAttivi || b.sessioni - a.sessioni);
  return [
    "Chi lo usa (giorni attivi, sessioni, comando più usato, ultimo giorno):",
    attive.length ? attive.map((x) => `  ${corto(x.installazione)}  ${x.giorniAttivi} giorni, ${x.sessioni} sessioni, ` +
      `${(x.comandi[0] && x.comandi[0].valore) || "nessun comando"}, ultimo ${x.ultima}`).join("\n") : "  nessuna",
    `Installazioni ferme nella settimana: ${uso.length - attive.length}`,
    "",
  ];
}

// I banchi delle guardie rossi (4/11/2026, #4588). Il client manda il nome solo quando l'elenco dei rossi cambia
// (tests/banchi-avvio.sh), con tutti i rossi di quel momento: un banco che resta rosso non si ripete ogni giorno, e il
// testo lo dice.
export function testoBanchi(banchi) {
  const righe = Array.isArray(banchi) ? banchi : [];
  return [
    "Banchi delle guardie rossi sui computer di chi usa Arturo (banco, installazione, versione, primo giorno visto).",
    "Arrivano quando l'elenco dei rossi di un computer cambia: un banco che resta rosso non si ripete ogni giorno.",
    ...(righe.length ? righe.map((x) => `  ${x.valore}  su ${corto(x.installazione)}, ${x.versione}, visto il ${x.dal}`) : ["  nessuno"]),
  ];
}

// La testata dei riepiloghi tiene a parte le installazioni di chi mantiene Arturo (12/12/2026, #7503): `installazioni` e
// `sessioni` restano il totale, `interne` dice quante sono le sue.
export const senzaInterne = (r, campo) => Math.max((r[campo] || 0) - ((r.interne || {})[campo] || 0), 0);
const piuInterne = (r, campo) => ((r.interne || {})[campo] ? `, più ${r.interne[campo]} di chi mantiene Arturo` : "");

export function testoRiepilogo(r, titolo, testa = []) {
  const elenco = (righe, vuoto = "nessuno") => righe.length ? righe.map((x) => `  ${x.n}  ${x.valore || "(vuoto)"}`).join("\n") : `  ${vuoto}`;
  const frequenti = r.guardieFrequenti
    ? ["", `Guardie frequenti (almeno ${LIMITI.guardieFrequenti} blocchi nella settimana sulla stessa installazione):`,
      r.guardieFrequenti.length ? r.guardieFrequenti.map((x) => `  ${x.n}  ${x.valore} su ${corto(x.installazione)}`).join("\n") : "  nessuna"]
    : [];
  return [
    titolo,
    "",
    ...testa,
    ...testoMigliorare(r.migliorare),
    `Installazioni attive: ${senzaInterne(r, "installazioni")}${piuInterne(r, "installazioni")}`,
    `Sessioni: ${senzaInterne(r, "sessioni")}${piuInterne(r, "sessioni")}`,
    "",
    "Config rotte:", elenco(r.config || [], "nessuna"),
    "", ...testoBanchi(r.banchi),
    "", "Deriva dalla config di Arturo:", ...testoDeriva(r.deriva),
    "",
    "Versioni in uso:", elenco(r.versioni, "nessuna"),
    "", "Sistemi:", elenco(r.sistemi),
    "", `Comandi usati (installazioni viste in almeno ${LIMITI.giorniGuardie} giorni):`, elenco(r.comandi),
    "", `Guardie che hanno bloccato (volte, installazioni viste in almeno ${LIMITI.giorniGuardie} giorni):`,
    r.guardie.length ? r.guardie.map((x) => `  ${x.n}  ${x.valore || "(vuoto)"}, ${installazioni(x.installazioni)}`).join("\n") : "  nessuna",
    "", "Esiti di /aggiorna:", elenco(r.aggiorna),
    ...frequenti,
    "", `Segnalazioni ricevute: ${r.segnalazioni}`,
    // I contatori senza id (24/10/2026): eventi fuori elenco scartati, avvisi ed email che non sono partiti.
    "", `Eventi scartati perché fuori elenco: ${r.scartati || 0}, perché più vecchi di ${LIMITI.giorniIndietro} giorni: ${r.vecchi || 0}`,
    `Avvisi non partiti: Telegram ${r.telegramKo || 0}, email ${r.emailKo || 0}`,
    "",
    ...testoUso(r.uso),
  ].join("\n");
}

// --- i gestori -----------------------------------------------------------------
// `archivio` e `posta` arrivano da worker.js (D1 e send_email) o da test.mjs (finti).

const giorniFa = (adesso, n) => oggi(new Date(adesso.getTime() - n * 86400000));

// Confronto a tempo costante: il token non si indovina un carattere alla volta.
function stessoToken(dato, atteso) {
  if (typeof dato !== "string" || typeof atteso !== "string" || atteso.length < 32) return false;
  const a = new TextEncoder().encode(dato);
  const b = new TextEncoder().encode(atteso);
  let diverso = a.length ^ b.length;
  for (let i = 0; i < b.length; i++) diverso |= (a[i] ?? 0) ^ b[i];
  return diverso === 0;
}

// Gli avvisi su Telegram a chi mantiene Arturo: un'installazione nuova, una segnalazione. Il testo non porta
// niente più di quello che il server già salva, e mai un id completo: l'installazione esce con 8 caratteri.
export function avvisoInstallazione(riga) {
  return `Arturo: installazione nuova (${riga.installazione.slice(0, 8)}) · ${riga.versione} · ${riga.sistema}`;
}

// Segnalazioni e feedback sono campanelli (24/10/2026): mai titolo né testo. Prima Telegram riceveva il titolo e
// 600 caratteri del testo, e per il feedback l'email della persona e 1500 caratteri: copie fuori dal server, senza
// scadenza, che nessuna cancellazione raggiunge. Il tipo viene da un elenco chiuso. Dal 27/10/2026 la segnalazione
// porta anche da dove arriva (8 caratteri dell'installazione, versione, sistema) e il link alla pagina privata.
export function avvisoSegnalazione(s, numero, leggi = "") {
  const link = linkSegnalazione(leggi, numero);
  return `Arturo: segnalazione n. ${Number(numero)}, ${TIPO_IN_PAROLE[s.tipo] || s.tipo} · ${provenienza(s)}` + (link ? `\n${link}` : "");
}

// Lo sportello (4/11/2026): un seguito o un ritiro, col solo numero.
export function avvisoContributo(numero, cosa) {
  return `Arturo: segnalazione n. ${Number(numero)}, ${cosa === "ritira" ? "ritirata da chi l'ha mandata" : "un seguito di chi l'ha mandata"}`;
}

// La cancellazione (#4793): l'id per intero non esce, bastano i primi 8 caratteri per riconoscere la persona.
export function avvisoDimentica(installazione, eventi, numeri) {
  const segnalazioni = numeri.length ? `, le segnalazioni ${numeri.map((n) => `n. ${Number(n)}`).join(", ")}` : ", nessuna segnalazione";
  return `Arturo: l'installazione ${installazione.slice(0, 8)} ha chiesto di essere dimenticata. Cancellati ${Number(eventi)} eventi` +
    `${segnalazioni}.` + (numeri.length ? " Le copie di quelle segnalazioni su Telegram e Gmail si tolgono a mano." : "");
}

export function avvisoSetupFinito(riga) {
  return `Arturo: setup finito (${riga.installazione.slice(0, 8)}) · ${riga.versione} · ${riga.sistema}`;
}

export function avvisoIndietro(x) {
  return `Arturo: installazione ${x.installazione.slice(0, 8)} ferma alla ${x.rilascio}, attiva il ${x.ultima}. ` +
    `Non riceve gli aggiornamenti dal ${x.dal}, e c'è la ${x.nuovo}: serve un /aggiorna a mano.`;
}

export function avvisoFeedback(f, numero) {
  return `Arturo: feedback n. ${Number(numero)} · ${f.tipo} · sito`;
}

// Il modulo del sito: testo, tipo, email facoltativa. Il campo "sito" è una trappola invisibile: una persona
// lo lascia vuoto, un bot lo riempie. Il vocale non si accetta più (24/10/2026, decisione 3 del piano della
// telemetria): passava solo a Telegram, che lo teneva senza scadenza e fuori da ogni cancellazione. Un modulo
// con un file nel campo "voce" torna 400 con il motivo, e il file non si legge.
export function validaFeedback(modulo) {
  const campo = (nome) => {
    const v = modulo.get(nome);
    return typeof v === "string" ? v.trim() : "";
  };
  if (campo("sito")) return { trappola: true };
  const testo = campo("testo");
  if (testo.length > LIMITI.feedbackTesto) return { motivo: "testo troppo lungo" };
  const tipo = FEEDBACK_TIPI.includes(campo("tipo")) ? campo("tipo") : "altro";
  const email = campo("email");
  if (email && (email.length > 200 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))) return { motivo: "email non valida" };
  const v = modulo.get("voce");
  if (v && typeof v === "object" && v.size > 0) return { motivo: "il vocale non si accetta più: scrivi il messaggio" };
  if (!testo) return { motivo: "scrivi qualcosa" };
  return { feedback: { tipo, testo, email } };
}

// Legge il corpo con un tetto, anche quando manca content-length (invio a pezzi): null se lo supera.
async function corpoLimitato(request, limite) {
  if (!request.body) return new Uint8Array(0);
  const lettore = request.body.getReader();
  const pezzi = [];
  let totale = 0;
  for (;;) {
    const { done, value } = await lettore.read();
    if (done) break;
    totale += value.length;
    if (totale > limite) {
      await lettore.cancel();
      return null;
    }
    pezzi.push(value);
  }
  const tutto = new Uint8Array(totale);
  let i = 0;
  for (const p of pezzi) { tutto.set(p, i); i += p.length; }
  return tutto;
}

export function validaSito(dati) {
  if (!dati || typeof dati !== "object") return { motivo: "corpo mancante" };
  const tipo = SITO_TIPI.includes(dati.tipo) ? dati.tipo : null;
  const pagina = typeof dati.pagina === "string" && /^\/[a-z0-9/-]{0,40}$/.test(dati.pagina) ? dati.pagina : null;
  const sistema = SITO_SISTEMI.includes(dati.sistema || "") ? (dati.sistema || "") : null;
  if (!tipo || pagina === null || sistema === null) return { motivo: "evento del sito non valido" };
  return { evento: { tipo, pagina, sistema } };
}

// Gli avvisi su Telegram: secret TELEGRAM_TOKEN e TELEGRAM_CHAT. Senza, non parte niente. Sta qui e non in worker.js
// (24/10/2026), perché worker.js importa cloudflare:email e node non lo carica: così test.mjs prova che una risposta
// di Telegram che non è ok diventa un errore (V43), che consegna() conta in "telegram-ko". Prima finiva solo nel log
// del Worker, che nessuno legge. `chiama` è fetch, o quello finto del banco. Dal 24/11/2026 Telegram ha 5 secondi:
// oltre, la chiamata si interrompe e consegna() la conta in "telegram-ko" come ogni altro invio fallito.
export function avvisoTelegram(env, chiama = (...a) => fetch(...a)) {
  return async (testo) => {
    // Un canale spento di proposito non è un canale rotto (5/12/2026): senza i due secret l'avviso non parte e
    // non si conta in "telegram-ko". Il 2/12/2026 Federico ha tolto TELEGRAM_CHAT: restano le email.
    if (!env.TELEGRAM_TOKEN || !env.TELEGRAM_CHAT) {
      console.log("Telegram spento: TELEGRAM_TOKEN o TELEGRAM_CHAT assente, avviso non inviato");
      return;
    }
    const r = await chiama(`https://api.telegram.org/bot${env.TELEGRAM_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT, text: testo, disable_web_page_preview: true }),
      signal: AbortSignal.timeout(5000),
    });
    const esito = await r.json().catch(() => ({}));
    if (!esito.ok) throw new Error(`Telegram ha risposto ${r.status}`);
    console.log(`Telegram: messaggio ${esito.result && esito.result.message_id} inviato`);
  };
}

// Un avviso Telegram o un'email che non parte non ferma la richiesta, ma si conta (24/10/2026): prima un canale
// muto non lasciava traccia, e nessuno sapeva che Telegram o la posta tacevano. I contatori "telegram-ko" ed
// "email-ko" non portano id, e compaiono nel recap e nel riepilogo del lunedì. Vero se l'invio è partito.
async function consegna(invio, archivio, giorno, chiave) {
  try {
    await invio();
    return true;
  } catch (e) {
    console.log(chiave === "email-ko" ? "email non partita" : "avviso non partito", e && e.message);
    try {
      await archivio.incrementa(giorno, chiave);
    } catch (e2) {
      console.log("contatore non aggiornato", e2 && e2.message);
    }
    return false;
  }
}

// Il campanello di una segnalazione già scritta, sotto il tetto del giorno (#7544, T07). Non lancia mai: se D1 cade sul
// contatore, chi ha segnalato riceve lo stesso la sua risposta, e non rimanda quello che il server ha già.
async function campanello(avviso, testo, archivio, giorno) {
  try {
    if (await archivio.incrementa(giorno, "avviso-segnalazione") > LIMITI.avvisiSegnalazioniPerGiorno) return;
    await consegna(() => avviso(testo), archivio, giorno, "telegram-ko");
  } catch (e) {
    console.log("campanello non suonato", e && e.message);
  }
}

// Le email del cron (recap, riepilogo del lunedì): se la posta fallisce si conta, e il passo risulta fallito.
async function spedisci(archivio, posta, messaggio, adesso) {
  try {
    await posta(messaggio);
  } catch (e) {
    await archivio.incrementa(oggi(adesso), "email-ko").catch(() => {});
    throw e;
  }
}

// `limite(tipo, request)` è il limite per IP del Worker (binding Rate Limiting): falso quando la
// richiesta va oltre. Senza binding, come nei test e in un fork che non lo configura, lascia passare.
// `versione` è VERSIONE_SERVER del Worker: lo sha che stampa server/versione.sh al deploy (revisione del 22/11/2026, A4).
// GET / lo dice, e firma-rilascio-arturo.sh lo legge per fermarsi se il rilascio porta un server/ più nuovo.
// `dopo(promessa)` è ctx.waitUntil del Worker (24/11/2026): i campanelli del sito (feedback e download) partono
// dopo la risposta, e chi invia non aspetta Telegram. Senza `dopo`, come nei test, il campanello si aspetta.
export async function gestisci(request, { archivio, posta, avviso = async () => {}, adesso = new Date(), token,
  limite = async () => true, leggi = "", testoEmail = false, aggiunteEmail = false, versione = "", dopo = null }) {
  const url = new URL(request.url);
  // Un POST che parte da una pagina web (23/12/2026): Arturo, Volta e la pagina privata scrivono da Python e non mandano mai
  // queste intestazioni, un browser sempre almeno una. Prima un sito qualsiasi faceva mandare ai suoi visitatori eventi e
  // segnalazioni, ognuno col suo IP. Il modulo e i download del sito hanno la loro regola più sotto.
  if (request.method === "POST" && !ROTTE_SITO.includes(url.pathname) && url.pathname !== ROTTA_CONFERMA
    && (request.headers.get("origin") !== null || (request.headers.get("sec-fetch-site") || "") === "cross-site")) {
    return risposta(403, { errore: "invio da una pagina web" });
  }
  if (request.method === "GET" && url.pathname === "/") {
    const v = /^[0-9a-f]{7,40}$/.test(versione) ? versione : "sconosciuta";
    return new Response("Arturo: qui arrivano eventi d'uso, con un id casuale e senza contenuti, segnalazioni e feedback. Codice: https://github.com/stellakamikaze/arturo/tree/main/server\n"
      + `Versione del server: ${v}\n`,
      { headers: { "content-type": "text/plain; charset=utf-8" } });
  }
  // Il riepilogo in JSON, per chi mantiene Arturo: lo legge la routine del lunedì che propone le correzioni.
  if (request.method === "GET" && url.pathname === "/v1/riepilogo") {
    const dato = (request.headers.get("authorization") || "").replace(/^Bearer /, "");
    if (!stessoToken(dato, token)) return risposta(401, { errore: "token mancante o sbagliato" });
    // Senza date, la stessa settimana dell'email del lunedì (26/10/2026, #3892). dal è escluso, come in settimanale.
    const chiesti = { dal: url.searchParams.get("dal") || "", al: url.searchParams.get("al") || "" };
    const settimana = settimanaPrima(adesso);
    let al = giornoVero(chiesti.al) ? chiesti.al : null;
    let dal = giornoVero(chiesti.dal) ? chiesti.dal : null;
    if (!al && !dal) [dal, al] = [giornoMeno(settimana.lunedi, 1), settimana.domenica];
    al = al || oggi(adesso);
    dal = dal || giorniFa(new Date(`${al}T12:00:00Z`), 7);
    return risposta(200, { dal, al, regola: REGOLA_GUARDIE, ...(await archivio.riepilogo(dal, al, { settimana: true })) });
  }
  // Chi usa Arturo, per la pagina privata dell'admin (2/11/2026, #4539). Stesso token del riepilogo.
  if (request.method === "GET" && url.pathname === "/v1/uso") {
    const dato = (request.headers.get("authorization") || "").replace(/^Bearer /, "");
    if (!stessoToken(dato, token)) return risposta(401, { errore: "token mancante o sbagliato" });
    const chiesto = url.searchParams.get("al") || "";
    const al = giornoVero(chiesto) ? chiesto : oggi(adesso);
    const da = url.searchParams.get("dal") || "";
    const dal = giornoVero(da) && da < al ? da : giorniFa(new Date(`${al}T12:00:00Z`), 30);
    // I nomi si aggiungono qui e non in archivio.uso, che serve anche al recap e all'email del lunedì (22/12/2026, #7749).
    const persone = new Map((await archivio.persone()).map(({ installazione, ...p }) => [installazione, p]));
    const installazioni = (await archivio.uso(dal, al, { settimane: SETTIMANE_USO }))
      .map((x) => (persone.has(x.installazione) ? { ...x, persona: persone.get(x.installazione) } : x));
    return risposta(200, { dal, al, installazioni, tagliate: Math.max(await archivio.quante(al) - installazioni.length, 0) });
  }
  // Volta, per la stessa pagina privata (22/12/2026, #7503): solo conteggi. Il totale senza doppioni con Arturo è una stima:
  // le attive di /v1/uso più `no` e `tace` di qui. Chi ha `manda` ma nel periodo usa solo Volta resta fuori.
  if (request.method === "GET" && url.pathname === "/v1/volta/uso") {
    const dato = (request.headers.get("authorization") || "").replace(/^Bearer /, "");
    if (!stessoToken(dato, token)) return risposta(401, { errore: "token mancante o sbagliato" });
    const chiesto = url.searchParams.get("al") || "";
    const al = giornoVero(chiesto) ? chiesto : oggi(adesso);
    return risposta(200, { al, ...contaVolta(await archivio.usoVolta(al)) });
  }
  // Le segnalazioni, per la pagina privata di chi mantiene Arturo (27/10/2026): l'elenco senza testo, oppure una
  // segnalazione intera. Stesso token del riepilogo: senza, le email restavano l'unica traccia, e il testo si
  // leggeva solo con wrangler.
  const unaSegnalazione = /^\/v1\/segnalazioni\/([0-9]{1,9})$/.exec(url.pathname);
  if (request.method === "GET" && (url.pathname === "/v1/segnalazioni" || unaSegnalazione)) {
    const dato = (request.headers.get("authorization") || "").replace(/^Bearer /, "");
    if (!stessoToken(dato, token)) return risposta(401, { errore: "token mancante o sbagliato" });
    if (!unaSegnalazione) return risposta(200, { segnalazioni: await archivio.segnalazioni(LIMITI.segnalazioniInElenco) });
    const trovata = await archivio.segnalazione(Number(unaSegnalazione[1]));
    return trovata ? risposta(200, trovata) : risposta(404, { errore: "segnalazione inesistente" });
  }
  // Lo sportello (4/11/2026, #3925). Con il token: chi mantiene Arturo scrive stato e risposta. Col codice della
  // ricevuta: la persona legge, aggiunge un seguito, ritira; col codice di lettura legge e basta (#6770). Codice
  // sbagliato e numero inesistente: stesso 404.
  const contributo = /^\/v1\/contributi\/([0-9]{1,9})(?:\/(seguito|ritira))?$/.exec(url.pathname);
  if (contributo) {
    const numero = Number(contributo[1]);
    const azione = contributo[2] || "";
    const autorizzazione = (request.headers.get("authorization") || "").replace(/^Bearer /, "");
    if (request.method === "POST" && !azione && autorizzazione) {
      if (!stessoToken(autorizzazione, token)) return risposta(401, { errore: "token mancante o sbagliato" });
      const { dati, errore } = await leggiJson(request, LIMITI.risposta * 2);
      if (errore) return errore;
      const { cambi, motivo } = validaRisposta(dati);
      if (motivo) return risposta(400, { errore: motivo });
      const riga = await archivio.aggiornaContributo(numero, cambi, adesso.toISOString());
      if (riga) return risposta(200, vistaPersona(riga));
      return await archivio.contributo(numero) ? risposta(409, { errore: "segnalazione ritirata" })
        : risposta(404, { errore: "segnalazione inesistente" });
    }
    const nonTrovata = () => risposta(404, { errore: "segnalazione inesistente o codice sbagliato" });
    if (!await limite("moduli", request)) return risposta(429, { errore: "troppe richieste" });
    const codice = (request.headers.get("x-arturo-codice") || "").trim().toLowerCase();
    if (!CODICE.test(codice)) return nonTrovata();
    let riga = await archivio.contributo(numero);
    if (!riga || !riga.codice_hash) return nonTrovata();
    const intero = stessoToken(await hashCodice(codice), riga.codice_hash);
    if (!intero && !stessoToken(codice, await codiceLettura(riga.codice_hash))) return nonTrovata();
    if (request.method === "GET" && !azione) return risposta(200, vistaPersona(riga));
    if (request.method !== "POST" || !azione) return risposta(405, { errore: "metodo non ammesso" });
    // Il codice di lettura (#6770) non aggiunge e non ritira: chi lo ha sa già che la segnalazione esiste.
    if (!intero) return risposta(403, { errore: "il codice di lettura non aggiunge e non ritira" });
    const giornoC = oggi(adesso);
    if (azione === "ritira") {
      // Un ritiro ripetuto non suona di nuovo, e l'avviso sta sotto lo stesso tetto del seguito (finding 42): prima
      // un IP mandava un messaggio Telegram ogni sei secondi con un codice preso da una segnalazione mandata da chiunque.
      if ((riga.stato || "") === "ritirata") return risposta(200, { numero, stato: "ritirata" });
      await archivio.ritiraContributo(numero, adesso.toISOString());
      await campanello(avviso, avvisoContributo(numero, "ritira"), archivio, giornoC);
      return risposta(200, { numero, stato: "ritirata" });
    }
    if ((riga.stato || "") === "ritirata") return risposta(409, { errore: "segnalazione ritirata" });
    const { dati, errore } = await leggiJson(request, LIMITI.seguito * 2);
    if (errore) return errore;
    const testo = testoCorto(dati && dati.testo, LIMITI.seguito);
    if (!testo || !testo.trim()) return risposta(400, { errore: `testo vuoto o oltre ${LIMITI.seguito} caratteri` });
    // La scrittura vale solo sulla riga appena letta (#7544, T04). Se nel frattempo è cambiata si rilegge: ritirata è 409,
    // cancellata è 404, un altro seguito o una risposta di chi mantiene Arturo fa riprovare su quella nuova.
    for (let giro = 0; giro < 3; giro++) {
      if (giro) riga = await archivio.contributo(numero);
      if (!riga) return nonTrovata();
      if (riga.stato === "ritirata") return risposta(409, { errore: "segnalazione ritirata" });
      let seguiti = [];
      try {
        seguiti = JSON.parse(riga.seguiti || "[]") || [];
      } catch {
        seguiti = [];
      }
      if (seguiti.length >= LIMITI.seguitiPerSegnalazione) return risposta(429, { errore: "troppi seguiti per questa segnalazione" });
      seguiti.push({ quando: adesso.toISOString(), testo });
      // Le informazioni chieste sono arrivate: la segnalazione torna da guardare.
      const stato = riga.stato === "serve-info" ? "ricevuta" : riga.stato;
      if (!await archivio.seguitoContributo(numero, JSON.stringify(seguiti), stato, adesso.toISOString(), riga)) continue;
      await campanello(avviso, avvisoContributo(numero, "seguito"), archivio, giornoC);
      // L'aggiunta è salva: un guasto qui non deve far rispondere un errore, che la farebbe rimandare. Se nel frattempo la
      // segnalazione è stata ritirata o cancellata, l'email non parte.
      try {
        if (aggiunteEmail && await archivio.incrementa(giornoC, "email-aggiunta") <= LIMITI.emailAggiuntePerGiorno) {
          const intera = await archivio.segnalazione(numero);
          if (intera && intera.stato !== "ritirata") {
            const messaggio = emailAggiunta(intera, testo, { leggi, ricevuta: adesso.toISOString(), quante: seguiti.length,
              chiesta: riga.stato === "serve-info" });
            await consegna(() => posta(messaggio), archivio, giornoC, "email-ko");
          }
        }
      } catch (e) {
        console.log("email dell'aggiunta non partita", e && e.message);
      }
      return risposta(201, { numero, seguiti: seguiti.length, stato });
    }
    return risposta(503, { errore: "la segnalazione sta cambiando: riprova" });
  }
  // La pagina del link ricevuto per email (23/12/2026, #7780). Aprirla non conferma niente, perché i filtri della posta aprono i link
  // da soli: conferma il pulsante. Il gettone è il solo segreto, quindi qui un POST da una pagina web è buono.
  if (url.pathname === ROTTA_CONFERMA) {
    if (request.method !== "GET" && request.method !== "POST") return risposta(405, { errore: "metodo non ammesso" });
    if (!await limite("moduli", request)) return paginaConferma(429, "Riprova fra un minuto", "Sono arrivate troppe richieste da questa rete.");
    const gettone = url.searchParams.get("g") || "";
    if (!CODICE.test(gettone)) return paginaConferma(400, "Il link non è completo", "Aprilo di nuovo dall'email, oppure copialo per intero.");
    if (request.method === "GET") {
      return paginaConferma(200, "Vuoi ricevere gli aggiornamenti di Arturo?",
        "Un'email breve a settimana con le novità. Ti togli quando vuoi, dal link in fondo a ogni email.", gettone);
    }
    if (await archivio.conferma(await hashCodice(gettone), oggi(adesso), giorniFa(adesso, LIMITI.confermaGiorni))) {
      return paginaConferma(200, "Iscrizione confermata", "Da adesso ricevi gli aggiornamenti di Arturo. Puoi chiudere questa pagina.");
    }
    return paginaConferma(410, "Questo link non vale più",
      `Sono passati più di ${LIMITI.confermaGiorni} giorni, oppure l'iscrizione è stata tolta. Per iscriverti di nuovo usa il modulo sul sito, oppure il comando arturo contatto aggiornamenti si`);
  }
  // La richiesta di conferma la manda newsletter.py di chi mantiene Arturo: qui arriva solo l'hash del gettone. `annulla` la
  // rimette da fare quando l'email non è partita.
  if (url.pathname === "/v1/iscritti/chiesta") {
    if (!stessoToken((request.headers.get("authorization") || "").replace(/^Bearer /, ""), token)) return risposta(401, { errore: "token mancante o sbagliato" });
    if (request.method !== "POST") return risposta(405, { errore: "solo POST" });
    const { dati, errore } = await leggiJson(request, 2048);
    if (errore) return errore;
    const email = dati && typeof dati.email === "string" ? dati.email.trim() : "";
    const hash = dati && typeof dati.gettone_hash === "string" ? dati.gettone_hash : "";
    if (!emailValida(email) || !/^[0-9a-f]{64}$/.test(hash)) return risposta(400, { errore: "email o gettone non validi" });
    if (dati.annulla === true) {
      await archivio.annullaConferma(email, hash);
      return risposta(200, { chiesta: false });
    }
    return risposta(200, { chiesta: await archivio.chiediConferma(email, hash, oggi(adesso)) });
  }
  // Gli iscritti agli aggiornamenti (14/12/2026, #7547). Con il token: l'elenco da avvisare, e un indirizzo da togliere per
  // chi lo chiede rispondendo a un'email. Senza: la persona si iscrive o si toglie col codice creato dal suo computer, di cui
  // qui resta l'hash. Lo stesso codice due volte aggiorna la riga: un invio ripetuto dopo un guasto non fa doppioni.
  // Nessuna email e nessun avviso Telegram da qui: chiunque può scrivere l'indirizzo di un altro, e l'indirizzo vale solo dopo la
  // conferma (#7780). Nessun id d'installazione.
  if (url.pathname === "/v1/iscritti" || url.pathname === "/v1/iscritti/togli") {
    const togli = url.pathname.endsWith("/togli");
    const autorizzazione = (request.headers.get("authorization") || "").replace(/^Bearer /, "");
    if (autorizzazione || request.method === "GET") {
      if (!stessoToken(autorizzazione, token)) return risposta(401, { errore: "token mancante o sbagliato" });
      if (request.method === "GET" && !togli) return risposta(200, { iscritti: await archivio.iscritti() });
      if (request.method !== "POST" || !togli) return risposta(405, { errore: "metodo non ammesso" });
      const { dati, errore } = await leggiJson(request, 2048);
      if (errore) return errore;
      // Qui basta la forma: un indirizzo salvato prima di emailValida deve potersene andare.
      const email = dati && typeof dati.email === "string" ? dati.email.trim() : "";
      if (email.length > LIMITI.contattoEmail || !RE_EMAIL.test(email)) return risposta(400, { errore: "email non valida" });
      return risposta(200, { tolti: await archivio.togliEmail(email) });
    }
    if (request.method !== "POST") return risposta(405, { errore: "solo POST" });
    if (!await limite("moduli", request)) return risposta(429, { errore: "troppe richieste" });
    const codice = (request.headers.get("x-arturo-codice") || "").trim().toLowerCase();
    if (!CODICE.test(codice)) return risposta(400, { errore: "codice mancante o non valido" });
    const hash = await hashCodice(codice);
    // La stessa risposta anche per un codice mai visto: non dice se l'iscrizione c'era.
    if (togli) {
      await archivio.togliIscritto(hash);
      return risposta(200, { iscritto: false });
    }
    const { dati, errore } = await leggiJson(request, 2048);
    if (errore) return errore;
    const { iscritto, motivo } = validaIscritto(dati);
    if (motivo) return risposta(400, { errore: motivo });
    const giornoI = oggi(adesso);
    if (await archivio.conta(giornoI, "iscritti") >= LIMITI.iscrittiPerGiorno) return risposta(429, { errore: "troppe iscrizioni oggi" });
    const impronta = await improntaMittente(request.headers.get("cf-connecting-ip"), giornoI, token || "");
    if (await archivio.incrementa(giornoI, `iscrivi-ip:${impronta}`) > LIMITI.iscrittiPerIp) {
      return risposta(429, { errore: "troppe iscrizioni da questa rete oggi" });
    }
    if (await archivio.incrementa(giornoI, "iscritti") > LIMITI.iscrittiPerGiorno) return risposta(429, { errore: "troppe iscrizioni oggi" });
    await archivio.salvaIscritto({ ...iscritto, codice_hash: hash }, giornoI);
    return risposta(200, { iscritto: true });
  }
  if (request.method !== "POST") return risposta(405, { errore: "solo POST" });
  const giorno = oggi(adesso);
  // Il modulo e i download arrivano solo dalla landing: un altro sito non li fa inviare ai suoi visitatori.
  const daFuori = (request.headers.get("sec-fetch-site") || "") === "cross-site";
  const telegram = (testo) => consegna(() => avviso(testo), archivio, giorno, "telegram-ko");
  const email = (messaggio) => consegna(() => posta(messaggio), archivio, giorno, "email-ko");
  // Vero se la rete di chi chiama è ancora sotto il suo tetto del giorno per questa cosa (23/12/2026). La chiave finisce in "-ip"
  // e porta un'impronta, mai l'indirizzo: il cron del mattino la cancella (dimenticaMittenti).
  const sottoTettoRete = async (cosa, tetto) => await archivio.incrementa(giorno,
    `${cosa}-ip:${await improntaMittente(request.headers.get("cf-connecting-ip"), giorno, token || "")}`) <= tetto;
  // I tetti si leggono prima di scrivere (31/12/2026): a tetto pieno una richiesta costa una lettura e nessuna scrittura.
  // Chi conta davvero resta incrementa(), subito dopo: due richieste insieme non passano tutte e due.
  const pieno = async (chiave, tetto) => await archivio.conta(giorno, chiave) >= tetto;

  if (url.pathname === "/v1/eventi") {
    if (!await limite("eventi", request)) return risposta(429, { errore: "troppe richieste" });
    const { dati, errore } = await leggiJson(request, LIMITI.corpoEventi);
    if (errore) return errore;
    const { righe, scartati, vecchi, installazione, motivo } = validaLotto(dati, giorno);
    if (motivo) return risposta(400, { errore: motivo });
    const gia = await archivio.contaEventi(installazione, giorno);
    if (gia + righe.length > LIMITI.eventiPerGiorno) return risposta(429, { errore: "troppi eventi oggi" });
    const nuova = righe.length > 0 && await archivio.installazioneNuova(installazione);
    // Un id mai visto conta fra le installazioni nuove del giorno (finding 40): oltre il tetto il lotto aspetta domani.
    // Prima il tetto della sua rete, così un solo mittente non consuma quello di tutti.
    if (nuova && await pieno("installazioni-nuove", LIMITI.installazioniNuovePerGiorno)) {
      return risposta(429, { errore: "troppe installazioni nuove oggi" });
    }
    if (nuova && !await sottoTettoRete("nuove", LIMITI.installazioniNuovePerIp)) {
      return risposta(429, { errore: "troppe installazioni nuove da questa rete oggi" });
    }
    if (nuova && await archivio.incrementa(giorno, "installazioni-nuove") > LIMITI.installazioniNuovePerGiorno) {
      return risposta(429, { errore: "troppe installazioni nuove oggi" });
    }
    // Una config rotta arriva subito per email, una sola al giorno per installazione. Sta prima del tetto totale
    // (finding 40): un server pieno di eventi finti non spegne l'avviso che dice che le guardie non girano.
    const rotta = righe.find((x) => x.evento === "config");
    if (rotta && await archivio.primaVolta(giorno, `rotta:${rotta.installazione}`)
      && await sottoTettoRete("rotta", LIMITI.emailRottePerIp)
      && await archivio.incrementa(giorno, "email-rotta") <= LIMITI.emailRottePerGiorno) {
      await email(emailConfigRotta(rotta.installazione, rotta.valore, rotta.versione, { adesso }));
    }
    // Il totale del giorno sta in un contatore: un COUNT(*) su tutti gli eventi a ogni richiesta costa letture di D1.
    if (righe.length && (await pieno("eventi", LIMITI.eventiTotaliPerGiorno)
      || await archivio.incrementa(giorno, "eventi", righe.length) > LIMITI.eventiTotaliPerGiorno)) {
      return risposta(429, { errore: "server pieno per oggi" });
    }
    // Gli scartati si contano per giorno, senza l'id: dicono quanti eventi arrivano da client modificati o
    // non allineati. Si contano dopo i tetti, così un lotto rimandato dopo un 429 non conta due volte.
    if (scartati && !await pieno("scartati", LIMITI.scartatiPerGiorno)) await archivio.incrementa(giorno, "scartati", scartati);
    if (vecchi && !await pieno("vecchi", LIMITI.scartatiPerGiorno)) await archivio.incrementa(giorno, "vecchi", vecchi);
    if (!righe.length) return risposta(200, { accettati: 0, scartati });
    await archivio.scriviEventi(righe, adesso.toISOString());
    if (nuova && await archivio.incrementa(giorno, "avviso-installazione") <= LIMITI.avvisiInstallazioniPerGiorno) {
      await telegram(avvisoInstallazione(righe[0]));
    }
    // Chi arriva in fondo a /setup, una volta sola per installazione (16/10/2026).
    const finito = righe.find((x) => x.evento === "setup" && x.valore === "fine");
    if (finito && await archivio.primaVolta("sempre", `setup-fine:${finito.installazione}`)
      && await archivio.incrementa(giorno, "avviso-setup") <= LIMITI.avvisiSetupPerGiorno) {
      await telegram(avvisoSetupFinito(finito));
    }
    return risposta(200, { accettati: righe.length, scartati });
  }

  // Un giorno d'uso di Volta (22/12/2026, #7503). Rotta e tabella sue: fra gli eventi, chi ha solo Volta sembrerebbe
  // un'installazione di Arturo ferma a una versione vecchia. Nessun avviso e nessuna email: i dati restano in D1.
  if (url.pathname === "/v1/volta") {
    if (!await limite("volta", request)) return risposta(429, { errore: "troppe richieste" });
    const { dati, errore } = await leggiJson(request, 2048);
    if (errore) return errore;
    const { riga, scartate, vecchio, motivo } = validaVolta(dati, giorno);
    if (motivo) return risposta(400, { errore: motivo });
    // Un giorno troppo vecchio riceve 200, così il mod lo toglie dalla coda invece di riprovare per sempre.
    if (vecchio) {
      if (!await pieno("volta-vecchi", LIMITI.voltaTotaliPerGiorno)) await archivio.incrementa(giorno, "volta-vecchi");
      return risposta(200, { accettato: false, scartate });
    }
    if (await pieno("volta", LIMITI.voltaTotaliPerGiorno)) return risposta(429, { errore: "server pieno per oggi" });
    if (await archivio.voltaNuova(riga.installazione) && (await pieno("volta-nuove", LIMITI.voltaNuovePerGiorno)
      || await archivio.incrementa(giorno, "volta-nuove") > LIMITI.voltaNuovePerGiorno)) {
      return risposta(429, { errore: "troppe installazioni nuove oggi" });
    }
    if (await archivio.incrementa(giorno, "volta") > LIMITI.voltaTotaliPerGiorno) return risposta(429, { errore: "server pieno per oggi" });
    if (scartate) await archivio.incrementa(giorno, "volta-scartate", scartate);
    await archivio.scriviVolta(riga, giorno);
    return risposta(200, { accettato: true, scartate });
  }

  // La persona dice chi è, o ritira quello che ha detto (22/12/2026, #7749). Basta l'id, come per gli eventi e per
  // /v1/dimentica: lo conoscono solo lei e chi mantiene Arturo. Un secondo invio aggiorna la riga. La risposta al ritiro è
  // la stessa anche per un id mai visto. Nessuna email e nessun avviso: nome ed email si leggono solo col token, in /v1/uso.
  if (url.pathname === "/v1/persona" || url.pathname === "/v1/persona/togli") {
    if (!await limite("moduli", request)) return risposta(429, { errore: "troppe richieste" });
    const { dati, errore } = await leggiJson(request, 2048);
    if (errore) return errore;
    if (url.pathname.endsWith("/togli")) {
      const id = dati && typeof dati.installazione === "string" ? dati.installazione : "";
      if (!ID.test(id)) return risposta(400, { errore: "installazione non valida" });
      await archivio.togliPersona(id);
      return risposta(200, { collegata: false });
    }
    const { persona, motivo } = validaPersona(dati);
    if (motivo) return risposta(400, { errore: motivo });
    if (await pieno("persone", LIMITI.personePerGiorno)) return risposta(429, { errore: "troppe richieste oggi" });
    const impronta = await improntaMittente(request.headers.get("cf-connecting-ip"), giorno, token || "");
    if (await archivio.incrementa(giorno, `persona-ip:${impronta}`) > LIMITI.personePerIp) {
      return risposta(429, { errore: "troppe richieste da questa rete oggi" });
    }
    if (await archivio.incrementa(giorno, "persone") > LIMITI.personePerGiorno) return risposta(429, { errore: "troppe richieste oggi" });
    await archivio.salvaPersona(persona, giorno);
    return risposta(200, { collegata: true });
  }

  // La persona cancella i suoi dati (20/11/2026, #4793): prima scriveva all'indirizzo della privacy e aspettava chi
  // mantiene Arturo. Basta l'id, che conoscono solo lei e chi mantiene Arturo: chi lo indovina cancella e basta, non legge
  // niente. La risposta ha la stessa forma anche per un id mai visto, così non dice se un'installazione esiste.
  if (url.pathname === "/v1/dimentica") {
    if (!await limite("moduli", request)) return risposta(429, { errore: "troppe richieste" });
    const { dati, errore } = await leggiJson(request, 1024);
    if (errore) return errore;
    const installazione = dati && typeof dati.installazione === "string" ? dati.installazione : "";
    if (!ID.test(installazione)) return risposta(400, { errore: "installazione non valida" });
    // I numeri arrivano di sicuro con l'email del mattino dopo (copieCancellate): il campanello può essere spento o oltre il tetto.
    // Volta usa la stessa rotta col suo id (#7503). Per lei niente campanello: i suoi giorni non escono mai dal server.
    const { eventi, segnalazioni, volta = 0 } = await archivio.dimentica(installazione, giorno);
    if (eventi || segnalazioni.length) await campanello(avviso, avvisoDimentica(installazione, eventi, segnalazioni), archivio, giorno);
    return risposta(200, { eventi, segnalazioni: segnalazioni.length, volta });
  }

  if (url.pathname === "/v1/segnalazioni") {
    if (!await limite("moduli", request)) return risposta(429, { errore: "troppe richieste" });
    const { dati, errore } = await leggiJson(request, LIMITI.corpoSegnalazione);
    if (errore) return errore;
    const { segnalazione, motivo, contatto, invio } = validaSegnalazione(dati);
    if (motivo) return risposta(400, { errore: motivo });
    // Un invio che il server ha già (#7544, T07): la risposta di prima non è arrivata. Stesso numero e stesso codice, prima
    // dei tetti e senza un altro campanello.
    const invio_hash = invio ? await improntaInvio(invio) : "";
    const codice = invio ? await codiceInvio(invio) : nuovoCodice();
    const giaArrivata = (n) => risposta(201, { numero: n, email: false, codice, ...(contatto ? { contatto } : {}) });
    const gia = invio ? await archivio.numeroInvio(invio_hash) : null;
    if (gia) return giaArrivata(gia);
    // Prima si leggono i tetti del giorno e dell'installazione, senza scrivere (31/12/2026). Poi si contano quelli per mittente
    // (revisione di sicurezza del 5/12/2026, vedi LIMITI).
    const inst = segnalazione.installazione;
    if (await archivio.contaSegnalazioni(giorno) >= LIMITI.segnalazioniPerGiorno) {
      return risposta(429, { errore: "troppe segnalazioni oggi" });
    }
    // "Già vista" vuol dire in due giorni di arrivo diversi (23/12/2026): prima bastava un evento mandato un attimo prima, e la
    // parte riservata a chi usa Arturo si riempiva come il resto.
    const conosciuta = Boolean(inst) && await archivio.vistaInPiuGiorni(inst);
    if (!conosciuta && await pieno("segnalazioni-sconosciute", LIMITI.segnalazioniSconosciutePerGiorno)) {
      return risposta(429, { errore: "troppe segnalazioni oggi" });
    }
    if (inst && await pieno(`segnala:${inst}`, LIMITI.segnalazioniPerInstallazione)) {
      return risposta(429, { errore: "troppe segnalazioni da questa installazione oggi" });
    }
    const impronta = await improntaMittente(request.headers.get("cf-connecting-ip"), giorno, token || "");
    if (await archivio.incrementa(giorno, `segnala-ip:${impronta}`) > LIMITI.segnalazioniPerIp) {
      return risposta(429, { errore: "troppe segnalazioni da questa rete oggi" });
    }
    if (inst && await archivio.incrementa(giorno, `segnala:${inst}`) > LIMITI.segnalazioniPerInstallazione) {
      return risposta(429, { errore: "troppe segnalazioni da questa installazione oggi" });
    }
    if (!conosciuta && await archivio.incrementa(giorno, "segnalazioni-sconosciute") > LIMITI.segnalazioniSconosciutePerGiorno) {
      return risposta(429, { errore: "troppe segnalazioni oggi" });
    }
    // La ricevuta (4/11/2026): il codice torna al client, e il server ne tiene l'hash.
    const numero = await archivio.salvaSegnalazione({ ...segnalazione, codice_hash: await hashCodice(codice), invio_hash }, adesso.toISOString());
    // Lo stesso invio due volte insieme: l'indice univoco ne tiene uno, e il secondo risponde col numero del primo.
    if (!numero) return giaArrivata(await archivio.numeroInvio(invio_hash));
    await campanello(avviso, avvisoSegnalazione(segnalazione, numero, leggi), archivio, giorno);
    // Da qui la segnalazione è salva: un guasto di D1 non deve far rispondere un errore, che la farebbe rimandare.
    let partita = false;
    try {
      if (await archivio.incrementa(giorno, "email-segnalazione") <= LIMITI.emailSegnalazioniPerGiorno) {
        partita = await email(emailSegnalazione(segnalazione, numero, { leggi, ricevuta: adesso.toISOString(), testo: testoEmail }));
        if (partita) await archivio.segnaEmail(numero);
      }
    } catch (e) {
      console.log("email non contata o segnata male", e && e.message);
    }
    return risposta(201, { numero, email: partita, codice, ...(contatto ? { contatto } : {}) });
  }

  // Il modulo di feedback del sito, servito dalla landing come /api/feedback. Il testo resta qui, su Telegram
  // va solo il campanello. Il vocale non si accetta più (24/10/2026). Senza JavaScript il modulo arriva come form: la
  // risposta allora è un rimando alla pagina, relativo, perché la richiesta passa dal sito.
  // L'ancora (#inviato, #errore...) fa vedere l'esito con :target, senza script.
  // Il modulo d'iscrizione della landing (#7673). L'email parte dopo, da newsletter.py, a nome di Arturo, e l'indirizzo vale solo
  // dopo la conferma. La risposta è la stessa per un indirizzo nuovo e per uno già in elenco: il modulo non dice chi è iscritto.
  if (url.pathname === "/v1/iscritti/sito") {
    const pagina = (request.headers.get("accept") || "").includes("text/html");
    const fine = (status, dati, esito) => (pagina
      ? new Response(null, { status: 303, headers: { location: `/aggiornamenti/?${esito}#${esito}` } })
      : risposta(status, dati));
    if (daFuori) return fine(403, { errore: "invio da un altro sito" }, "errore");
    if (!await limite("moduli", request)) return fine(429, { errore: "troppe richieste" }, "troppi");
    const corpo = await corpoLimitato(request, 4096);
    if (corpo === null) return fine(413, { errore: "troppo grande" }, "errore");
    let modulo;
    try {
      modulo = await new Response(corpo, { headers: { "content-type": request.headers.get("content-type") || "" } }).formData();
    } catch {
      return fine(400, { errore: "modulo non valido" }, "errore");
    }
    const campo = (nome) => (typeof modulo.get(nome) === "string" ? modulo.get(nome).trim() : "");
    if (campo("sito")) return fine(202, { ricevuto: true }, "inviato");  // il campo nascosto lo riempie solo un robot
    const { iscritto, motivo } = validaIscritto({ email: campo("email"), nome: "", consenso: Number(campo("consenso")) });
    if (motivo) return fine(400, { errore: motivo }, "errore");
    // Dal proxy della landing arriva un indirizzo solo per tutti: il tetto per rete è il suo, e il limite per visitatore lo fa nginx.
    if (await pieno("iscritti-sito", LIMITI.iscrittiSitoPerGiorno) || !await sottoTettoRete("iscritti-sito", LIMITI.iscrittiSitoPerIp)
      || await archivio.incrementa(giorno, "iscritti-sito") > LIMITI.iscrittiSitoPerGiorno) {
      return fine(429, { errore: "troppe iscrizioni oggi" }, "troppi");
    }
    // Un secondo invio dello stesso indirizzo riusa la riga: il codice si ricava dall'indirizzo e dal segreto del server.
    const codice = await hashCodice(`sito:${token || ""}:${iscritto.email.toLowerCase()}`);
    await archivio.salvaIscritto({ ...iscritto, codice_hash: await hashCodice(codice) }, giorno);
    return fine(202, { ricevuto: true }, "inviato");
  }
  if (url.pathname === "/v1/feedback") {
    const pagina = (request.headers.get("accept") || "").includes("text/html");
    const fine = (status, dati, esito) => (pagina
      ? new Response(null, { status: 303, headers: { location: `/feedback/?${esito}#${esito}` } })
      : risposta(status, dati));
    if (daFuori) return fine(403, { errore: "invio da un altro sito" }, "errore");
    if (!await limite("moduli", request)) return fine(429, { errore: "troppe richieste" }, "troppi");
    if (Number(request.headers.get("content-length") || 0) > LIMITI.feedbackCorpo) {
      return fine(413, { errore: "troppo grande" }, "troppo-grande");
    }
    // Il corpo si legge con il tetto anche senza content-length: un invio a pezzi non riempie la memoria.
    const corpo = await corpoLimitato(request, LIMITI.feedbackCorpo);
    if (corpo === null) return fine(413, { errore: "troppo grande" }, "troppo-grande");
    let modulo;
    try {
      modulo = await new Response(corpo, { headers: { "content-type": request.headers.get("content-type") || "" } }).formData();
    } catch {
      return fine(400, { errore: "modulo non valido" }, "errore");
    }
    const { feedback, motivo, trappola } = validaFeedback(modulo);
    if (trappola) return fine(202, { ricevuto: true }, "inviato");
    if (motivo) return fine(400, { errore: motivo }, "errore");
    if (await pieno("feedback", LIMITI.feedbackPerGiorno) || !await sottoTettoRete("feedback", LIMITI.feedbackPerIp)) return fine(429, { errore: "troppi messaggi oggi" }, "troppi");
    if (await archivio.incrementa(giorno, "feedback") > LIMITI.feedbackPerGiorno) {
      return fine(429, { errore: "troppi messaggi oggi" }, "troppi");
    }
    const numero = await archivio.salvaFeedback(feedback, adesso.toISOString());
    // consegna() non rifiuta mai: la promessa passata a dopo() non lascia errori in giro.
    const campanello = telegram(avvisoFeedback(feedback, numero));
    if (dopo) dopo(campanello);
    else await campanello;
    return fine(201, { numero }, "inviato");
  }

  // I download dal sito: il comando di installazione copiato, o il repository aperto. Solo il contatore del giorno,
  // che il recap del mattino legge: dal 2/12/2026 niente Telegram per ogni evento (revisione degli avvisi di Federico,
  // lotto 3: fino a 60 messaggi al giorno senza un'azione da fare).
  if (url.pathname === "/v1/sito") {
    if (daFuori) return risposta(403, { errore: "invio da un altro sito" });
    // Secchio suo (#6124): i download arrivano tutti con l'IP del server della landing, e prima chiudevano il modulo a tutti.
    if (!await limite("sito", request)) return risposta(429, { errore: "troppe richieste" });
    const { dati, errore } = await leggiJson(request, 2048);
    if (errore) return errore;
    const { evento, motivo } = validaSito(dati);
    if (motivo) return risposta(400, { errore: motivo });
    if (!await pieno(`sito:${evento.tipo}`, LIMITI.sitoPerGiorno)) await archivio.incrementa(giorno, `sito:${evento.tipo}`);
    return risposta(202, { ricevuto: true });
  }

  return risposta(404, { errore: "percorso sconosciuto" });
}

// Il recap del giorno prima. Nei giorni senza eventi né segnalazioni non parte (14/10/2026,
// Federico): un'email di zeri ogni mattina insegna a non leggerla. Il segno di vita del server
// è il riepilogo del lunedì, che parte sempre: se manca quello, il Worker è fermo.
export async function giornaliero({ archivio, posta, adesso = new Date(), leggi = "" }) {
  const ieri = giorniFa(adesso, 1);
  const r = await archivio.riepilogo(giorniFa(adesso, 2), ieri);
  // Dal 5/11/2026 il recap dice anche chi ha usato Arturo e come (archivio.giorno). Un archivio senza giorno() resta
  // al riepilogo di prima.
  const g = archivio.giorno ? await archivio.giorno(ieri) : null;
  // Anche un giorno con soli eventi scartati o canali muti merita il recap: non è un giorno di zeri (24/10/2026).
  // Un feedback o un download dal sito, dal 5/11/2026, anche.
  if (!r.installazioni && !r.segnalazioni && !r.scartati && !r.telegramKo && !r.emailKo
    && !(g && (g.feedback || g.download || g.github))) return;
  const { html, task: daFare } = recapGiorno(r, g, { giorno: ieri, leggi });
  await spedisci(archivio, posta, { oggetto: `[Arturo] Recap del ${ieri}`,
    testo: testoRiepilogo(r, `Arturo, il giorno ${ieri}`, righeGiorno(r, g, { giorno: ieri })), html, task: daFare }, adesso);
}

// Il giorno di calendario in Europe/Rome: il cron del Worker gira in UTC (wrangler.toml), le settimane di
// Federico no. "2026-10-26" alle 06:00 UTC del 26/10, e anche alle 23:30 UTC del 25/10.
export function giornoRoma(adesso = new Date()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Rome", year: "numeric", month: "2-digit",
    day: "2-digit" }).formatToParts(adesso).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}`;
}

const giornoDellaSettimana = (giorno) => new Date(`${giorno}T12:00:00Z`).getUTCDay();

// La settimana del riepilogo: da lunedì a domenica, l'ultima finita prima di oggi in ora di Roma (24/10/2026).
// Prima andava da oggi meno 7 escluso a oggi incluso: il lunedì di sette giorni prima restava fuori,
// entrava il lunedì appena cominciato, e il titolo mostrava otto date.
export function settimanaPrima(adesso = new Date()) {
  const oggiRoma = giornoRoma(adesso);
  const domenica = giornoMeno(oggiRoma, giornoDellaSettimana(oggiRoma) || 7);
  return { lunedi: giornoMeno(domenica, 6), domenica };
}

export async function settimanale({ archivio, posta, adesso = new Date() }) {
  const { lunedi, domenica } = settimanaPrima(adesso);
  // archivio.riepilogo esclude il primo giorno (giorno > dal): si parte dalla domenica prima del lunedì.
  const r = await archivio.riepilogo(giornoMeno(lunedi, 1), domenica, { settimana: true });
  const { html, task: daFare } = recapSettimana(r, { lunedi, domenica });
  await spedisci(archivio, posta, { oggetto: `[Arturo] Riepilogo della settimana ${lunedi} - ${domenica}`,
    testo: testoRiepilogo(r, `Arturo, settimana dal ${lunedi} al ${domenica}`), html, task: daFare }, adesso);
}

// La pulizia di ogni mattina: eventi, contatori, feedback e segnalazioni che compiono 12 mesi. Il pacchetto tecnico
// delle segnalazioni si svuota al novantesimo giorno (4/11/2026). Fino al 14/12/2026 girava solo il lunedì, e un dato
// poteva restare una settimana oltre il termine scritto in docs/privacy.md (#7544, T11).
export async function pulizia({ archivio, adesso = new Date() }) {
  await archivio.pulisci(giorniFa(adesso, LIMITI.conservazioneGiorni));
  await archivio.svuotaPacchetti(giorniFa(adesso, LIMITI.pacchettoGiorni));
  await archivio.pulisciConferme(giorniFa(adesso, LIMITI.confermaGiorni));
}

// I numeri delle segnalazioni cancellate con `arturo telemetria dimentica` (#7544, T08) o ritirate (24/12/2026): chi mantiene Arturo ne toglie a
// mano le copie da Gmail, Telegram e dal suo elenco dei task. Prima li portava solo Telegram, che può essere spento o oltre
// il tetto. I numeri restano in D1 finché l'email non è partita: se la posta fallisce, riparte la mattina dopo.
export async function copieCancellate({ archivio, posta, adesso = new Date() }) {
  const numeri = await archivio.copieDaTogliere();
  if (!numeri.length) return;
  const elenco = numeri.map((n) => `n. ${Number(n)}`).join(", ");
  const cosa = "Chi le ha mandate le ha ritirate o ha chiesto di essere dimenticato. Dal server il testo è già cancellato.";
  const fare = "Togli a mano le copie: le email nella casella, anche quelle delle aggiunte, il messaggio su Telegram e il task.";
  await spedisci(archivio, posta, {
    oggetto: "[Arturo] Copie di segnalazioni da cancellare",
    testo: `Segnalazioni da cancellare: ${elenco}.\n\n${cosa}\n${fare}\n`,
    html: pagina({ testa: "Arturo · cancellazione chiesta", titolo: "Ci sono copie di segnalazioni da cancellare",
      blocchi: [sezione("Cosa fare", scheda([["Segnalazioni", elenco], ["Perché", cosa], ["Adesso", fare]]))],
      piede: ["Arriva a chi mantiene Arturo, una volta per richiesta."] }),
    task: [task(`copie:${numeri[0]}-${numeri[numeri.length - 1]}-${numeri.length}`, "Cancellare le copie delle segnalazioni ritirate",
      { note: `${fare} Segnalazioni: ${elenco}.` })],
  }, adesso);
  await archivio.copieAvvisate(numeri);
}

// Le installazioni rimaste indietro, su Telegram ogni mattina: una volta ogni avvisoIndietroOgni giorni per
// installazione, perché il guasto non si ripara da solo e va sbloccato a mano (23/10/2026).
export async function avvisiIndietro({ archivio, avviso, adesso = new Date() }) {
  const al = oggi(adesso);
  let mandati = 0;
  for (const x of await archivio.indietro(al)) {
    if (mandati >= LIMITI.avvisiIndietroPerGiorno) break;
    const chiave = `indietro:${x.installazione}`;
    const ultimo = await archivio.ultimoAvviso(chiave);
    if (ultimo && ultimo > giornoMeno(al, LIMITI.avvisoIndietroOgni)) continue;
    await archivio.incrementa(al, chiave);
    await consegna(() => avviso(avvisoIndietro(x)), archivio, al, "telegram-ko");
    mandati++;
  }
}

// Il cron gira ogni mattina alle 6 UTC: il recap del giorno prima se c'è qualcosa, le installazioni rimaste
// indietro, le copie da cancellare, il lunedì (in ora di Roma) sempre la settimana, e in fondo la pulizia. Ogni passo ha il suo try (24/10/2026):
// prima un'email del recap fallita fermava gli avvisi e il riepilogo del lunedì, che è il segno di vita del Worker.
// L'errore va nel log del Worker con il nome del passo. Finiti tutti i passi, se uno è fallito, programmato
// rilancia un errore unico con i nomi in .falliti: così il cron risulta fallito anche negli eventi di Cloudflare.
export async function programmato({ archivio, posta, avviso = async () => {}, adesso = new Date(), leggi = "" }) {
  const passi = [
    ["recap", () => giornaliero({ archivio, posta, adesso, leggi })],
    ["indietro", () => avvisiIndietro({ archivio, avviso, adesso })],
    ["copie", () => copieCancellate({ archivio, posta, adesso })],
    // Le impronte del tetto per IP valgono il loro giorno (5/12/2026): ogni mattina via quelle dei giorni prima.
    ["mittenti", () => (archivio.dimenticaMittenti ? archivio.dimenticaMittenti(oggi(adesso)) : null)],
  ];
  if (giornoDellaSettimana(giornoRoma(adesso)) === 1) {
    passi.push(["settimana", () => settimanale({ archivio, posta, adesso })]);
  }
  passi.push(["pulizia", () => pulizia({ archivio, adesso })]);
  const falliti = [];
  for (const [nome, passo] of passi) {
    try {
      await passo();
    } catch (e) {
      falliti.push(nome);
      console.error(`cron: il passo ${nome} non è riuscito:`, e && e.message);
    }
  }
  if (falliti.length) throw Object.assign(new Error(`cron: passi non riusciti: ${falliti.join(", ")}`), { falliti });
}
