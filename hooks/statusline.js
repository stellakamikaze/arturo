#!/usr/bin/env node
// Claude Code Statusline
// Shows: model | current task | project@branch* | context usage | quota

const fs = require('fs');
const path = require('path');
const os = require('os');
const child_process = require('child_process');

// --- Nome del modello -------------------------------------------------------
// "Opus 5 (1M context)" -> "Opus5·1M": meno caratteri, stessa famiglia e stessa
// finestra di contesto. Un nome non riconosciuto torna intatto.
function abbreviaModello(nome) {
  try {
    return String(nome)
      .replace(/\s*\((\d+(?:\.\d+)?[MK])\s+context\)/i, '·$1')
      .replace(/^([A-Za-z]+)\s+(\d)/, '$1$2')
      .trim() || String(nome);
  } catch (e) {
    return nome;
  }
}

// --- Segmento git -----------------------------------------------------------
// Il ramo si legge da .git/HEAD: nessun processo, nessuna attesa.
// Il flag di modifiche (*) NON si deduce dalle mtime: la mtime di .git/index si
// muove solo con `git add`, quindi un tree modificato e non staged risulterebbe
// pulito. Serve `git status`, che qui gira in un figlio staccato al massimo ogni
// 15 s e scrive una cache; la statusline legge solo la cache. Qualunque errore:
// niente flag, il ramo resta. La cache sta in cache/, che git ignora.
const CLAUDE_DIR = process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude');

// Lo slug del progetto della config: la prima riga di arturo/orsa-slug.local, se valida, altrimenti
// "claude-config". Uguale a slug_orsa() di scheda-terminale.py (1/12/2026).
function slugOrsa() {
  try {
    for (const r of fs.readFileSync(path.join(CLAUDE_DIR, 'arturo', 'orsa-slug.local'), 'utf8').split(/\r?\n/)) {
      const riga = r.split('#')[0].trim();
      if (riga) return /^[a-z0-9][a-z0-9-]{0,39}$/.test(riga) ? riga : 'claude-config';
    }
  } catch (e) { /* file assente: vale la base */ }
  return 'claude-config';
}
const GIT_CACHE_DIR = path.join(CLAUDE_DIR, 'cache', 'statusline');
const GIT_REFRESH_MIN_S = 15;        // frequenza minima dei tentativi
const GIT_CACHE_MAX_S = 120;         // oltre: flag nascosto, cache troppo vecchia
const GIT_SCRITTURA_MIN_S = 3;       // età minima del .tmp prima di promuoverlo
const GIT_VIVO_MAX_S = 600;          // oltre: il pid del git precedente non si guarda più (pid riusato)
// Su Windows detached vuol dire DETACHED_PROCESS: il processo resta senza console e ogni git figlio
// ne apre una visibile, la finestra che lampeggia (review del 7/11/2026, finding 54). Senza detached,
// con stdio 'ignore', windowsHide dà CREATE_NO_WINDOW e i figli ereditano la console nascosta.
const STACCATO = process.platform !== 'win32';
// I segni della barra (23/11/2026). La console di Windows coi suoi font (Consolas, Lucida Console, i raster
// di cmd) mostra bene solo i caratteri di CP850: ↑ ✓ … diventano quadratini. Windows Terminal li mostra, e
// lì c'è WT_SESSION. ARTURO_SEGNI=ascii o unicode sceglie a mano (anche per i banchi). │ █ ░ · stanno in CP850.
const SEGNI_ASCII = process.env.ARTURO_SEGNI === 'ascii' ||
  (process.env.ARTURO_SEGNI !== 'unicode' && process.platform === 'win32' && !process.env.WT_SESSION);
const SEGNI = SEGNI_ASCII ? { su: '^', fatto: 'ok', taglio: '...' } : { su: '↑', fatto: '✓', taglio: '…' };
// Senza detached però libuv mette il figlio in un job con KILL_ON_JOB_CLOSE: muore quando la barra esce,
// prima di finire git status o controlla (#5119, provato su Windows 11 il 10/11/2026). Su Windows il lavoro
// lo lancia allora un Python ponte, nascosto: il nipote esce da solo dal job (libuv lo crea con
// SILENT_BREAKAWAY_OK), senza finestra, e il ponte finisce subito. Node aspetta il ponte, non il nipote.
const PONTE_WIN = [
  'import subprocess, sys',
  'uscita = open(sys.argv[1], "wb") if sys.argv[1] else subprocess.DEVNULL',
  'p = subprocess.Popen(sys.argv[2:], stdin=subprocess.DEVNULL, stdout=uscita, stderr=subprocess.DEVNULL,',
  '                     creationflags=0x08000000 | 0x00000200)',
  'sys.stderr.write(str(p.pid))',
].join('\n');

// Lancia argv senza aspettarlo, con lo stdout nel file `uscita` (o da nessuna parte), e passa il pid a
// suPid. Non solleva mai.
function lanciaStaccato(argv, uscita, suPid) {
  try {
    if (STACCATO) {
      const fd = uscita ? fs.openSync(uscita, 'w') : 'ignore';
      try {
        const p = child_process.spawn(argv[0], argv.slice(1),
          { detached: STACCATO, windowsHide: true, stdio: ['ignore', fd, 'ignore'], shell: false });
        p.on('error', () => {});
        if (p.pid && suPid) suPid(p.pid);
        p.unref();
      } finally {
        if (fd !== 'ignore') { try { fs.closeSync(fd); } catch (e) {} }
      }
      return;
    }
    if (uscita) fs.closeSync(fs.openSync(uscita, 'w'));  // la data del .tmp frena subito il giro dopo
    const p = child_process.spawn('python3', ['-I', '-c', PONTE_WIN, uscita || '', ...argv],
      { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'], shell: false });
    let pid = '';
    p.on('error', () => {});
    p.stderr.on('data', (d) => { pid += d; });
    p.on('close', () => { if (suPid && /^\d+$/.test(pid.trim())) suPid(Number(pid.trim())); });
  } catch (e) {}
}

function gitRamo(gitDir) {
  try {
    const head = fs.readFileSync(path.join(gitDir, 'HEAD'), 'utf8').trim();
    const m = head.match(/^ref:\s*(.+)$/);
    return m ? m[1].replace(/^refs\/heads\//, '') : head.slice(0, 7); // staccata: sha corto
  } catch (e) {
    return '';
  }
}

function gitChiave(root) {
  return require('crypto').createHash('sha1').update(root).digest('hex').slice(0, 12);
}

function gitMtime(p) {
  try { return fs.statSync(p).mtimeMs; } catch (e) { return 0; }
}

// Promuove l'uscita di un `git status` finito e legge lo stato corrente.
// { sporco, fresca } — non solleva mai.
function gitStatoCache(root) {
  try {
    const base = path.join(GIT_CACHE_DIR, `git-${gitChiave(root)}`);
    const tmp = `${base}.tmp`;
    const mTmp = gitMtime(tmp);
    // Il .tmp diventa lo stato solo quando git ha finito di scriverci: prima si
    // leggerebbe un file troncato e ogni refresh spegnerebbe il flag per un attimo.
    if (mTmp && (Date.now() - mTmp) > GIT_SCRITTURA_MIN_S * 1000) {
      try { fs.renameSync(tmp, base); } catch (e) {}
    }
    const st = fs.statSync(base);
    const eta = Math.max(0, (Date.now() - st.mtimeMs) / 1000);
    if (eta > GIT_CACHE_MAX_S) return { sporco: false, fresca: false };
    return { sporco: st.size > 0, fresca: true };
  } catch (e) {
    return { sporco: false, fresca: false };
  }
}

// Un `git status` staccato che scrive direttamente nel .tmp. --no-optional-locks
// impedisce a git di riscrivere l'index sotto le altre sessioni. core.fsmonitor=false: la configurazione di una
// cartella ricevuta può nominare un programma, e la barra lo avviava da sola (OPZIONI_GIT di radici.py).
// Un filtro (clean, process) nella configurazione della cartella è un altro programma che git status avvia: con un
// filtro o un file incluso il comando lo prepara radici.py, che li spegne. Senza, la strada diretta costa meno.
function gitStatoArgv(root, gitDir) {
  let comune = gitDir;
  try { comune = path.resolve(gitDir, fs.readFileSync(path.join(gitDir, 'commondir'), 'utf8').trim()); } catch (e) {}
  for (const f of [path.join(comune, 'config'), path.join(gitDir, 'config.worktree')]) {
    let testo = '';
    try { testo = fs.readFileSync(f, 'utf8'); } catch (e) { if (e.code !== 'ENOENT') testo = 'filter'; }
    if (/filter|include/i.test(testo)) return ['python3', path.join(__dirname, 'radici.py'), 'stato', root];
  }
  return ['git', '-c', 'core.fsmonitor=false', '-C', root, '--no-optional-locks', 'status', '--porcelain',
    '--ignore-submodules=dirty'];
}

function gitRichiediRefresh(root, gitDir) {
  try {
    const base = path.join(GIT_CACHE_DIR, `git-${gitChiave(root)}`);
    const tmp = `${base}.tmp`;
    const ultimo = Math.max(gitMtime(base), gitMtime(tmp));
    if (ultimo && (Date.now() - ultimo) < GIT_REFRESH_MIN_S * 1000) return;
    // Un git status appeso (disco lento, cartella sincronizzata) non si moltiplica: finché il
    // precedente è vivo non se ne lancia un altro (finding 59).
    const pidFile = `${base}.pid`;
    if (gitVivo(pidFile)) return;
    fs.mkdirSync(GIT_CACHE_DIR, { recursive: true });
    lanciaStaccato(gitStatoArgv(root, gitDir), tmp,
      (pid) => { try { fs.writeFileSync(pidFile, String(pid)); } catch (e) {} });
  } catch (e) {}
}

function gitVivo(pidFile) {
  try {
    const scritto = gitMtime(pidFile);
    if (!scritto || Date.now() - scritto > GIT_VIVO_MAX_S * 1000) return false;
    const pid = Number(fs.readFileSync(pidFile, 'utf8').trim());
    if (!Number.isInteger(pid) || pid <= 0) return false;
    process.kill(pid, 0); // nessun segnale: lancia un errore se il processo non c'è più
    return true;
  } catch (e) {
    return e && e.code === 'EPERM'; // vivo ma di un altro utente: pid riusato, conta come vivo fino alla scadenza
  }
}

// Come git, la ricerca del repository non sale dentro una cartella di GIT_CEILING_DIRECTORIES: oltre quel
// limite git non vede il repo, e la barra mostrava il ramo di un repository che git ignora (revisione del 4/12/2026).
function soffittiGit() {
  const fuori = new Set();
  for (const s of (process.env.GIT_CEILING_DIRECTORIES || '').split(path.delimiter)) {
    if (!s || !path.isAbsolute(s)) continue;
    fuori.add(path.resolve(s));
    fuori.add(realeO(s));
  }
  return fuori;
}

function realeO(p) {
  try { return fs.realpathSync(p); } catch (e) { return p; }
}

function gitInfo(dir) {
  try {
    const soffitti = soffittiGit();
    let cur = path.resolve(dir);
    for (let i = 0; i < 40; i += 1) {
      const candidato = path.join(cur, '.git');
      let st = null;
      try { st = fs.statSync(candidato); } catch (e) { st = null; }
      if (st) {
        let gitDir = candidato;
        if (st.isFile()) { // worktree o submodule: .git è un file "gitdir: ..."
          const m = fs.readFileSync(candidato, 'utf8').match(/^gitdir:\s*(.+)$/m);
          if (!m) return null;
          gitDir = path.resolve(cur, m[1].trim());
        }
        const stato = gitStatoCache(cur);
        gitRichiediRefresh(cur, gitDir);
        // principale: il repository vero anche da un worktree (<repo>/.git/worktrees/<nome>), come la scheda
        const wt = gitDir.match(/^(.*)[\\/]\.git[\\/]worktrees[\\/][^\\/]+$/);
        return { root: cur, principale: wt ? wt[1] : cur, ramo: gitRamo(gitDir), sporco: stato.fresca && stato.sporco };
      }
      const su = path.dirname(cur);
      if (su === cur || (soffitti.size && (soffitti.has(su) || soffitti.has(realeO(su))))) return null;
      cur = su;
    }
    return null;
  } catch (e) {
    return null;
  }
}

// --- Aggiornamento di Arturo -----------------------------------------------
// bin/aggiornamenti.py scrive lo stato in session-env/aggiornamento.json. La barra lo legge e, al
// massimo una volta all'ora, lancia un controllo staccato (i tag col clone, il catalogo col plugin): come
// Claude Code, un aggiornamento arrivato mentre lavori si vede qui. Si installa da solo alla chiusura, col
// clone e dal 10/11/2026 anche col plugin; con gli aggiornamenti a mano lo installa /aggiorna.
const AGG_FILE = path.join(CLAUDE_DIR, 'session-env', 'aggiornamento.json');
const AGG_TENTATIVO = path.join(CLAUDE_DIR, 'session-env', 'aggiornamento-controllo');
const AGG_ORA_S = 3600;

// Col plugin una sessione rimasta aperta gira ancora dalla copia di prima: hook e mod nuovi partono solo alla
// riapertura. L'avvio scrive con quale versione gira la sessione (bin/aggiornamenti.py, segna_sessione).
function numeroVersione(testo) {
  const m = /(\d{1,4})\.(\d{1,4})\.(\d{1,6})/.exec(String(testo || ''));
  return m ? m.slice(1).map(Number) : null;
}

function daRiaprire(sessione) {
  try {
    if (!/^[A-Za-z0-9_-]{1,80}$/.test(sessione || '')) return '';
    const sua = numeroVersione(fs.readFileSync(path.join(CLAUDE_DIR, 'session-env', 'versione-sessione', sessione), 'utf8'));
    const voci = (JSON.parse(fs.readFileSync(path.join(CLAUDE_DIR, 'plugins', 'installed_plugins.json'), 'utf8')).plugins || {})['arturo@arturo'] || [];
    const voce = voci.find(v => v && v.scope === 'user') || voci[0] || {};
    const installata = numeroVersione(voce.version);
    if (!sua || !installata) return '';
    for (let i = 0; i < 3; i++) {
      if (installata[i] !== sua[i]) return installata[i] > sua[i] ? installata.join('.') : '';
    }
  } catch (e) {}
  return '';
}

// Lo stesso conto di fermo_da_un_giorno in bin/aggiornamenti.py (14/11/2026, S2): pronta da più di 24 ore, e nessuna
// chiusura vera di Claude Code nelle ultime 24. Chi lavora solo con /clear e la rotazione non la installava mai.
function fermoDaUnGiorno(stato, adesso) {
  if (!stato || stato.stato !== 'pronto' || !stato.pronto_da) return false;
  const ultima = Math.max(Number(stato.pronto_da) || 0, Number(stato.chiusura_vera) || 0);
  return ((adesso === undefined ? Date.now() : adesso) / 1000) - ultima > 86400;
}

function aggiornamentoSegmento(sessione) {
  let stato = {};
  try { stato = JSON.parse(fs.readFileSync(AGG_FILE, 'utf8')) || {}; } catch (e) { stato = {}; }
  try {
    const controllato = Number(stato.controllato || 0) * 1000;
    const tentato = gitMtime(AGG_TENTATIVO);
    // Fuori da Arturo (nessun bin/aggiornamenti.py) non lancia niente, e senza stato il segmento tace.
    // Il codice sta accanto a questo file: ~/.claude nel clone, la cartella del plugin col plugin (#4860).
    // Solo da un'installazione vera: un checkout di sviluppo (git, fuori da ~/.claude) non controlla niente.
    const CODICE_AGG = path.join(__dirname, '..');
    const AGG_SCRIPT = path.join(CODICE_AGG, 'bin', 'aggiornamenti.py');
    let vero = '';
    try { vero = fs.realpathSync(CODICE_AGG) === fs.realpathSync(CLAUDE_DIR) ? 'clone' : ''; } catch (e) {}
    if (!vero && fs.existsSync(path.join(CODICE_AGG, '.claude-plugin', 'plugin.json'))
      && (!fs.existsSync(path.join(CODICE_AGG, '.git')) || /[\\/]plugins[\\/]cache[\\/][^\\/]+[\\/][^\\/]+[\\/][^\\/]+$/.test(path.resolve(CODICE_AGG)))) vero = 'plugin'; // come fiducia.py
    if (vero && fs.existsSync(AGG_SCRIPT) && Date.now() - controllato > AGG_ORA_S * 1000 && (!tentato || Date.now() - tentato > AGG_ORA_S * 1000)) {
      fs.mkdirSync(path.dirname(AGG_TENTATIVO), { recursive: true });
      fs.writeFileSync(AGG_TENTATIVO, '');
      lanciaStaccato(['python3', AGG_SCRIPT, 'controlla'], '', null);
    }
  } catch (e) {}
  // Un allarme sulla firma viene prima: a chi ha una copia non verificata non si dice "riapri".
  const riapri = daRiaprire(sessione);
  if (riapri && stato.compromesso !== true) return ` │ \x1b[36m${SEGNI.su} Arturo ${riapri} installata · riapri Claude Code\x1b[0m`;
  const versione = String(stato.versione || '').replace(/[\x00-\x1f\x7f]/g, '').slice(0, 30);
  if (!versione) return '';
  if (fermoDaUnGiorno(stato)) return ` │ \x1b[33m${SEGNI.su} Arturo ${versione} · chiudi e riapri Claude Code: /clear non basta\x1b[0m`;
  if (stato.stato === 'pronto') return ` │ \x1b[36m${SEGNI.su} Arturo ${versione} · si installa alla chiusura\x1b[0m`;
  // Una firma che manca o non torna non si scavalca con /aggiorna (17/10/2026, #3504).
  // La copia non verificata è rimasta installata e la chiusura ha disattivato il plugin (11/11/2026).
  if (stato.compromesso === true && stato.disattivato === true) return ` │ \x1b[31m! Arturo disattivato: la copia ${versione} non è verificata. Segnala a chi mantiene Arturo. Dopo la sua risposta: claude plugin enable arturo@arturo\x1b[0m`;
  if (stato.compromesso === true) return ` │ \x1b[31m! Arturo ${versione} · possibile compromissione: non aggiornare, segnala a chi mantiene Arturo\x1b[0m`;
  if (stato.non_verificabile === true) return ` │ \x1b[33m${SEGNI.su} Arturo ${versione} · aggiorna git e OpenSSH per installarlo\x1b[0m`;
  if (stato.stato === 'manuale' || stato.stato === 'bloccato') return ` │ \x1b[33m${SEGNI.su} Arturo ${versione} · serve /aggiorna\x1b[0m`;
  return '';
}

// --- Sessione chiusa con /fine (proposta n. 71, 18/11/2026) ----------------
// La stessa regola di sessione_chiusa in hooks/scheda-terminale.py: un handoff degli ultimi 7 giorni con la riga
// "- Sessione: <id>", e nessun messaggio della persona dopo. La scheda diventa viola, la barra lo dice in fondo.
const CHIUSA_GIORNI = 7;

function ultimoMessaggio(transcript) {
  try {
    const fd = fs.openSync(transcript, 'r');
    let testo = '';
    try {
      const dim = fs.fstatSync(fd).size;
      const quanto = Math.min(dim, 262144);
      const buf = Buffer.alloc(quanto);
      fs.readSync(fd, buf, 0, quanto, dim - quanto);
      testo = buf.toString('utf8');
    } finally { fs.closeSync(fd); }
    const righe = testo.split('\n');
    for (let i = righe.length - 1; i >= 0; i--) {
      if (!righe[i].replace(/ /g, '').includes('"type":"user"')) continue;
      let voce;
      try { voce = JSON.parse(righe[i]); } catch (e) { continue; }
      if (voce.type !== 'user' || voce.isMeta || voce.isCompactSummary) continue;
      const c = voce.message && voce.message.content;
      if (Array.isArray(c) && c.some(x => x && x.type === 'tool_result')) continue;
      const t = Date.parse(voce.timestamp || '');
      return Number.isFinite(t) ? t / 1000 : 0;
    }
  } catch (e) {}
  return 0;
}

// La ricerca legge ogni handoff della settimana (56 ms con 720 handoff, 18/11/2026): il risultato si tiene in
// cache/statusline/chiusa-<sessione>.json finché nessuna cartella degli handoff cambia. Un handoff nuovo cambia la
// sua cartella; /fine rilanciato riscrive lo stesso file, che porta già la riga della sessione.
function sessioneChiusa(sessione, transcript, adesso) {
  if (!/^[\w-]{8,64}$/.test(sessione || '')) return '';
  const riga = `- Sessione: ${sessione}`;
  const ora = (adesso === undefined ? Date.now() : adesso) / 1000;
  const base = path.join(CLAUDE_DIR, 'data', 'handoffs');
  const memo = path.join(GIT_CACHE_DIR, `chiusa-${sessione}.json`);
  let firma = '';
  try {
    firma = fs.readdirSync(base).map(c => { try { return `${c}:${fs.statSync(path.join(base, c)).mtimeMs}`; } catch (e) { return c; } }).join('|');
    const visto = JSON.parse(fs.readFileSync(memo, 'utf8'));
    if (visto.firma === firma && (!visto.progetto || visto.migliore >= ora - CHIUSA_GIORNI * 86400)) {
      return visto.progetto && transcript && ultimoMessaggio(transcript) > visto.migliore ? '' : (visto.progetto || '');
    }
  } catch (e) {}
  let migliore = 0, progetto = '';
  try {
    for (const cartella of fs.readdirSync(base)) {
      let nomi = [];
      try { nomi = fs.readdirSync(path.join(base, cartella)); } catch (e) { continue; }
      for (const nome of nomi) {
        if (!/^HANDOFF_.*\.md$/.test(nome)) continue;
        const f = path.join(base, cartella, nome);
        try {
          const quando = fs.statSync(f).mtimeMs / 1000;
          if (quando < ora - CHIUSA_GIORNI * 86400 || quando <= migliore) continue;
          if (fs.readFileSync(f, 'utf8').split(/\r?\n/).includes(riga)) { migliore = quando; progetto = cartella; }
        } catch (e) {}
      }
    }
  } catch (e) { return ''; }
  try {
    fs.mkdirSync(GIT_CACHE_DIR, { recursive: true });
    const tmp = `${memo}.${process.pid}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify({ firma, progetto, migliore }));
    fs.renameSync(tmp, memo);
  } catch (e) {}
  if (progetto && transcript && ultimoMessaggio(transcript) > migliore) return '';
  return progetto;
}

function chiusuraSegmento(sessione, transcript) {
  const progetto = sessioneChiusa(sessione, transcript).replace(/[^\w.-]/g, '').slice(0, 40);
  return progetto ? ` │ \x1b[48;5;98;97;1m ${SEGNI.fatto} chiusa · /inizio ${progetto} \x1b[0m` : '';
}

// --- L'aspetto della persona (proposta n. 73, 18/11/2026) ------------------
// ~/.claude/personale/aspetto.json, fuori da git: i pezzi spenti e un file suo che accoda un testo. Gli stessi nomi
// di hooks/aspetto_valori.py, che lo legge per la scheda e per `arturo aspetto`. Un valore sbagliato non conta.
const PEZZI_BARRA = ['contesto', 'quota', 'aggiornamento', 'chiusa', 'task'];

function aspettoBarra() {
  try {
    const dati = JSON.parse(fs.readFileSync(path.join(CLAUDE_DIR, 'personale', 'aspetto.json'), 'utf8'));
    const barra = dati && typeof dati.barra === 'object' && dati.barra ? dati.barra : {};
    const spenti = new Set((Array.isArray(barra.spenti) ? barra.spenti : []).filter(x => PEZZI_BARRA.includes(x)));
    const aggiunta = typeof barra.aggiunta === 'string' && /^[A-Za-z0-9_-]{1,40}\.js$/.test(barra.aggiunta) ? barra.aggiunta : '';
    return { spenti, aggiunta };
  } catch (e) {
    return { spenti: new Set(), aggiunta: '' };
  }
}

// Il file della persona gira con la sua fiducia, come personale/session-start.sh. Un errore, o un testo che non
// è testo, non rompe la barra: si tolgono i caratteri di controllo tranne i colori SGR, e il testo si ferma a 60.
function aggiuntaPersona(nome, dati) {
  if (!nome) return '';
  try {
    const modulo = require(path.join(CLAUDE_DIR, 'personale', nome));
    const funzione = typeof modulo === 'function' ? modulo : modulo && modulo.default;
    if (typeof funzione !== 'function') return '';
    const testo = String(funzione(dati) || '');
    const pulito = testo.replace(/\x1b\[[0-9;]*m|[\x00-\x1f\x7f-\x9f]/g, m => (m.length > 1 ? m : ''));
    const visibile = pulito.replace(/\x1b\[[0-9;]*m/g, '');
    if (!visibile.trim()) return '';
    return ` │ ${visibile.length > 60 ? visibile.slice(0, 60 - SEGNI.taglio.length) + SEGNI.taglio : pulito}\x1b[0m`;
  } catch (e) {
    return '';
  }
}

// --- Quota dell'abbonamento ------------------------------------------------
// Arriva già su stdin (`rate_limits`): nessuna lettura, nessun processo.
// Chiavi assenti (prima della prima risposta, o piano senza limiti dichiarati,
// o uso via API) -> segmento vuoto. Le due finestre della quota si dicono in
// parole, "5 ore" e "settimana": alla sera del Computer Club del 27/10/2026 chi
// leggeva "5h 84%" lo prendeva per la quota della settimana.
const QUOTA_FILE = path.join(GIT_CACHE_DIR, 'quota.json');
const GIORNI = ['dom', 'lun', 'mar', 'mer', 'gio', 'ven', 'sab'];

function hhmm(d) {
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

// L'ultima quota vista, per /guidami: sa quanto resta e quando si azzera senza
// chiederlo alla persona. Si scrive solo quando cambia, con rename atomico; sta
// in cache/, che git ignora e gli aggiornamenti non toccano.
function salvaQuota(corta, lunga) {
  try {
    const dati = JSON.stringify({ cinque_ore: corta, settimana: lunga });
    let prima = '';
    try { prima = fs.readFileSync(QUOTA_FILE, 'utf8'); } catch (e) {}
    if (prima === dati) return;
    fs.mkdirSync(GIT_CACHE_DIR, { recursive: true });
    const tmp = `${QUOTA_FILE}.${process.pid}.tmp`;
    fs.writeFileSync(tmp, dati);
    fs.renameSync(tmp, QUOTA_FILE);
  } catch (e) {
    // La barra non si ferma per un file di appoggio
  }
}

function quotaSegmento(rate) {
  try {
    if (!rate || typeof rate !== 'object') return '';
    const leggi = f => {
      const v = rate[f];
      if (!v || typeof v !== 'object') return null;
      const p = v.used_percentage;
      if (typeof p !== 'number' || !Number.isFinite(p)) return null;
      const r = typeof v.resets_at === 'number' && Number.isFinite(v.resets_at) ? v.resets_at : null;
      return { pct: Math.max(0, Math.min(100, Math.round(p))), resets: r };
    };
    const corta = leggi('five_hour');
    const lunga = leggi('seven_day');
    if (!corta && !lunga) return '';
    salvaQuota(corta, lunga);

    const picco = Math.max(corta ? corta.pct : 0, lunga ? lunga.pct : 0);
    const colore = picco >= 90 ? '\x1b[5;31m' : picco >= 75 ? '\x1b[38;5;208m'
      : picco >= 50 ? '\x1b[33m' : '\x1b[32m';
    // L'orario di azzeramento delle 5 ore si vede sempre: dice quanto tempo resta
    // per usare quello che avanza. Quello della settimana solo da 75%, col giorno.
    const azzera = (v, conGiorno) => {
      if (!v || v.resets === null) return '';
      const d = new Date(v.resets * 1000);
      if (Number.isNaN(d.getTime())) return '';
      return `, si azzera ${conGiorno ? GIORNI[d.getDay()] + ' ' : 'alle '}${hhmm(d)}`;
    };
    const pezzi = [];
    if (corta) pezzi.push(`5 ore ${corta.pct}%${azzera(corta, false)}`);
    if (lunga) pezzi.push(`settimana ${lunga.pct}%${lunga.pct >= 75 ? azzera(lunga, true) : ''}`);
    return ` │ ${colore}quota ${pezzi.join(' · ')}\x1b[0m`;
  } catch (e) {
    return '';
  }
}


// Lo slug di una cartella, come lo calcolano /inizio e /fine.
// I tetti della riga: progetto, ramo e task lasciano posto a contesto e quota anche in un riquadro stretto.
const PROGETTO_MAX = 24, RAMO_MAX = 16, TASK_MAX = 36;
// Fuori i caratteri di controllo: il ramo viene da .git/HEAD, il progetto dal nome di una cartella, e una sequenza lì
// dentro cambiava titolo o colori del terminale (revisione di sicurezza del 23/12/2026, E7).
function senzaControlli(testo) {
  return String(testo || '').replace(/[\x00-\x1f\x7f-\x9f]/g, '');
}
function accorcia(testo, max) {
  const s = senzaControlli(testo);
  return s.length > max ? s.slice(0, max - SEGNI.taglio.length) + SEGNI.taglio : s;
}

function slug(nome) {
  return String(nome).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
}

// Il progetto che scheda-terminale.py ha salvato per la sessione in cache/scheda/<sessione>.json.
// Fuori i caratteri di controllo: il nome finisce dentro le sequenze della barra.
function progettoScheda(sessione) {
  const id = String(sessione || '').replace(/[^\w-]/g, '').slice(0, 64);
  if (!id) return '';
  try {
    const s = JSON.parse(fs.readFileSync(path.join(CLAUDE_DIR, 'cache', 'scheda', id + '.json'), 'utf8'));
    return typeof s.progetto === 'string' ? s.progetto.replace(/[\x00-\x1f\x7f-\x9f]/g, '').slice(0, 40) : '';
  } catch (e) {
    return '';
  }
}


// Read JSON from stdin
let input = '';
// Timeout guard: if stdin doesn't close within 3s (e.g. pipe issues on
// Windows/Git Bash), exit silently instead of hanging.
const stdinTimeout = setTimeout(() => process.exit(0), 3000);
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => input += chunk);
// La compattazione automatica scatta ad autoCompactWindow token (settings.json o settings.local.json della config),
// prima della fine della finestra del modello. Il 23/11/2026, con 1M di finestra e autoCompactWindow 300000, una
// sessione si è compattata a 266.797 token, cioè al 27% della scala grezza: l'avviso del 50% non arrivava mai (#6492,
// B5). Qui la percentuale usata si riporta sulla finestra che conta davvero. Senza la chiave, o con una finestra del
// modello già più piccola, resta la scala grezza.
function finestraCompattazione() {
  let finestra = 0;
  for (const nome of ['settings.json', 'settings.local.json']) {
    try {
      const v = JSON.parse(fs.readFileSync(path.join(CLAUDE_DIR, nome), 'utf8').replace(/^\uFEFF/, '')).autoCompactWindow;
      if (Number.isInteger(v) && v > 0) finestra = v;
    } catch (e) { /* file assente o rotto: conta l'altro */ }
  }
  return finestra;
}

// La finestra in token su cui si misura il contesto usato: autoCompactWindow se è più piccola di quella del modello.
function scalaContesto(finestraModello) {
  const compattazione = finestraCompattazione();
  return compattazione > 0 && !(compattazione >= finestraModello) ? compattazione : finestraModello;
}

function usatoNellaFinestra(remaining, finestraModello, uso) {
  const compattazione = finestraCompattazione();
  // Con i token di current_usage la scala si calcola qui. Claude Code 2.1.336 calcola già remaining_percentage
  // sulla finestra della compattazione: moltiplicarla di nuovo dava 90% a 82mila token su 300mila (4/12/2026).
  const token = uso && typeof uso === 'object'
    ? ['input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens']
        .reduce((s, k) => s + (Number.isFinite(uso[k]) ? uso[k] : 0), 0)
    : 0;
  const scala = scalaContesto(finestraModello);
  if (token > 0 && scala > 0) return token * 100 / scala;
  const grezzo = 100 - remaining;
  if (!(finestraModello > 0) || !(compattazione > 0) || compattazione >= finestraModello) return grezzo;
  return grezzo * finestraModello / compattazione;
}

process.stdin.on('end', () => {
  clearTimeout(stdinTimeout);
  try {
    const data = JSON.parse(input);
    const model = data.model?.display_name || 'Claude';
    const dir = data.workspace?.current_dir || process.cwd();
    const session = data.session_id || '';
    const remaining = data.context_window?.remaining_percentage;

    // Context usato: una scala sola per statusline, context-monitor e la regola della rotazione (3/10/2026; in
    // Arturo dal 20/10/2026; la soglia sta solo in bin/rotazione.py). Prima la barra normalizzava sul context
    // utile (tolto il 16,5% di autocompact) e mostrava ~7 punti in più di quanto dicesse la regola.
    // Con autoCompactWindow più piccola della finestra del modello la scala è quella finestra (#6492, B5).
    let ctx = '';
    if (remaining != null) {
      const usato = usatoNellaFinestra(remaining, data.context_window?.context_window_size, data.context_window?.current_usage);
      const used = Math.max(0, Math.min(100, Math.round(usato)));
      const rimasto = usato === 100 - remaining ? remaining : 100 - used;

      // Write context metrics to bridge file for the context-monitor PostToolUse hook.
      // The monitor reads this file to inject agent-facing warnings when context is low.
      // Reject session IDs with path separators or traversal sequences to prevent
      // a malicious session_id from writing files outside the temp directory.
      const sessionSafe = session && !/[/\\]|\.\./.test(session);
      if (sessionSafe) {
        try {
          const bridgePath = path.join(os.tmpdir(), `claude-ctx-${session}.json`);
          const bridgeData = JSON.stringify({
            session_id: session,
            remaining_percentage: rimasto,
            used_pct: used,
            // La scala in token: context-monitor.py ci calcola il punto dell'autocompact (9/12/2026).
            finestra: scalaContesto(data.context_window?.context_window_size) || undefined,
            timestamp: Math.floor(Date.now() / 1000)
          });
          fs.writeFileSync(bridgePath, bridgeData);
        } catch (e) {
          // Silent fail -- bridge is best-effort, don't break statusline
        }
      }

      // Build progress bar (10 segments)
      const filled = Math.floor(used / 10);
      const bar = '█'.repeat(filled) + '░'.repeat(10 - filled);

      // Soglie: 55 giallo, 65 arancio (rotazione), 80 critico
      if (used < 55) {
        ctx = ` \x1b[32m${bar} ${used}%\x1b[0m`;
      } else if (used < 65) {
        ctx = ` \x1b[33m${bar} ${used}%\x1b[0m`;
      } else if (used < 80) {
        ctx = ` \x1b[38;5;208m${bar} ${used}%\x1b[0m`;
      } else {
        ctx = ` \x1b[5;31m[CRITICO] ${bar} ${used}%\x1b[0m`;
      }
    }

    // Task in corso: i task nativi stanno in tasks/<id della sessione>/<n>.json. Fino a ottobre 2026
    // stavano in tasks/session-<primi 8 caratteri>/, che resta il ripiego (review del 7/11/2026,
    // finding 57: col nome nuovo il segmento non compariva più). Fino al 15/10/2026 il ramo leggeva
    // todos/, che non esiste piu'.
    let task = '';
    const homeDir = os.homedir();
    // Respect CLAUDE_CONFIG_DIR for custom config directory setups
    const claudeDir = process.env.CLAUDE_CONFIG_DIR || path.join(homeDir, '.claude');
    const valida = Boolean(session) && /^[\w-]+$/.test(session);
    const tasksDir = valida ? [path.join(claudeDir, 'tasks', session), path.join(claudeDir, 'tasks', `session-${session.slice(0, 8)}`)]
      .find(d => fs.existsSync(d)) : undefined;
    if (tasksDir) {
      try {
        for (const f of fs.readdirSync(tasksDir).filter(f => f.endsWith('.json'))) {
          try {
            const t = JSON.parse(fs.readFileSync(path.join(tasksDir, f), 'utf8'));
            if (t.status === 'in_progress') { task = t.activeForm || t.subject || ''; break; }
          } catch (e) {}
        }
      } catch (e) {
        // Silently fail on file system errors - don't break statusline
      }
    }

    // Luogo: il progetto che la scheda del terminale ha trovato per questa sessione (/inizio, un alias
    // che lancia arturo contesto, i file scritti), poi il repository e infine la cartella
    // (segnalazione n. 35, 29/10/2026). Il ramo, con * se ci sono modifiche, solo se il repository è
    // quel progetto: aperta dalla home, la sessione non mostra il ramo di un altro repository.
    // Il confronto passa dallo slug dai due lati: la scheda può avere un nome di cartella ("Due Mondi"),
    // la config vale slugOrsa() ("claude-config" di base) e un worktree vale il suo repository principale (#4262).
    const git = gitInfo(dir);
    const daCartella = git ? path.basename(git.principale) : path.basename(dir);
    const scheda = progettoScheda(session);
    const progetto = scheda || daCartella;
    const slugRepo = git && path.resolve(git.principale) === path.resolve(CLAUDE_DIR) ? slugOrsa() : slug(daCartella);
    // Tetti ai pezzi lunghi (14/11/2026, chi mantiene Arturo: "il nome progetto in basso non mi fa vedere le percentuali
    // di utilizzo"): progetto, ramo e task senza tetto superavano la larghezza del riquadro, e Claude Code
    // tagliava la riga in fondo, proprio su contesto e quota. Il ramo di un worktree perde "worktree-".
    const ramo = git && git.ramo ? accorcia(git.ramo.replace(/^worktree-/, ''), RAMO_MAX) : '';
    const luogo = ramo && (!scheda || slugRepo === slug(scheda))
      ? `${accorcia(progetto, PROGETTO_MAX)}\x1b[0m\x1b[2m@${ramo}${git.sporco ? '*' : ''}`
      : accorcia(progetto, PROGETTO_MAX);

    // Output
    const aspetto = aspettoBarra();
    const pezzo = (nome, fai) => (aspetto.spenti.has(nome) ? '' : fai());
    if (aspetto.spenti.has('contesto')) ctx = '';
    const quota = pezzo('quota', () => quotaSegmento(data.rate_limits)) + pezzo('aggiornamento', () => aggiornamentoSegmento(session))
      + pezzo('chiusa', () => chiusuraSegmento(session, data.transcript_path || '')) + aggiuntaPersona(aspetto.aggiunta, data);
    const sigla = abbreviaModello(model);
    task = aspetto.spenti.has('task') ? '' : accorcia(task, TASK_MAX);
    if (task) {
      process.stdout.write(`\x1b[2m${sigla}\x1b[0m │ \x1b[1m${task}\x1b[0m │ \x1b[2m${luogo}\x1b[0m${ctx}${quota}`);
    } else {
      process.stdout.write(`\x1b[2m${sigla}\x1b[0m │ \x1b[2m${luogo}\x1b[0m${ctx}${quota}`);
    }
  } catch (e) {
    // Silent fail - don't break statusline on parse errors
  }
});
