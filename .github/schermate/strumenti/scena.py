"""Una scena: casa vuota, Arturo installato come plugin di sessione, Claude Code vero in uno pseudo-terminale, risposte dal copione."""
import base64, fcntl, json, os, pty, re, select, shutil, signal, struct, subprocess, sys, termios, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from recita import Recita
QUI = Path(__file__).resolve().parent
VERA = Path.home()
FUORI = Path("/Users/Shared/schermate-arturo")   # il percorso si legge nella domanda della guardia: niente nome utente
# Non .cache né tmp: lì la guardia sulle cancellazioni tace
ART = Path(os.environ.get("ARTURO_PROVA") or (VERA / ".claude/arturo/radice").read_text().strip())
SHELL = sorted((VERA / "Library/Caches/ms-playwright").glob("chromium_headless_shell-*/*/chrome-headless-shell"))[-1]
CLAUDE = shutil.which("claude")
CHIAVE = "finta-" + "0" * 40

def libreria(nome):
    """Un pacchetto npm scaricato una volta in FUORI: xterm.js disegna i byte del terminale."""
    d = FUORI / "npm" / nome.split("/")[-1]
    if not d.is_dir():
        d.mkdir(parents=True)
        subprocess.run(["npm", "pack", nome, "--silent"], cwd=d, check=True, capture_output=True)
        subprocess.run(["tar", "xzf", next(d.glob("*.tgz")).name], cwd=d, check=True)
    return d / "package"

def ambiente(casa, porta=0):
    e = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "TMPDIR", "SHELL", "USER", "LOGNAME")}
    e.update(HOME=str(casa), TERM="xterm-256color", FORCE_HYPERLINK="1", COLORTERM="truecolor", LANG="it_IT.UTF-8", ANTHROPIC_API_KEY=CHIAVE, ANTHROPIC_BASE_URL="http://127.0.0.1:%d" % porta,
             DISABLE_AUTOUPDATER="1", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_TELEMETRY="1", ARTURO_TELEMETRIA="0", ARTURO_CODICE=str(ART), PYTHONDONTWRITEBYTECODE="1",
             CLAUDE_CODE_SUBPROCESS_ENV_SCRUB="0", IS_SANDBOX="0")
    return e

def arturo(casa, *a, dentro=None):
    r = subprocess.run([sys.executable, str(ART / "bin/arturo"), *a], env=ambiente(casa), cwd=str(dentro or casa), capture_output=True, text=True, timeout=90)
    return r.returncode, r.stdout, r.stderr

class Terminale:
    def __init__(self, casa, cartella, copione, col=112, righe=40, extra=()):
        self.casa, self.col, self.righe, self.dati = casa, col, righe, b""
        self.r = Recita(copione, FUORI / ("recita-%s.log" % casa.name))
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(cartella)
            os.execve(CLAUDE, [CLAUDE, "--plugin-dir", str(ART), "--permission-mode", "default", *extra], ambiente(casa, self.r.porta))
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", righe, col, 0, 0)); os.kill(self.pid, signal.SIGWINCH)
    def leggi(self, secondi):
        fine = time.time() + secondi
        while time.time() < fine:
            if select.select([self.fd], [], [], 0.1)[0]:
                try: self.dati += os.read(self.fd, 65536)
                except OSError: return False
        return True
    def aspetta(self, testo, tetto=60, dopo=1.5, da=0):
        fine = time.time() + tetto
        while time.time() < fine:
            self.leggi(0.3)
            if testo.replace(" ", "") in self.piatto()[da:]: self.leggi(dopo); return True
        return False
    def piatto(self):
        t = re.sub(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)|\x1b\[[0-9;?<>=:]*[ -/]*[@-~]|\x1b.", "", self.dati.decode("utf-8", "replace"))
        return re.sub(r"\s", "", t)
    def tasti(self, s, dopo=0.6): os.write(self.fd, s.encode()); self.leggi(dopo)
    def scatta(self, nome, titolo, scala=2, taglia=None):
        x, u = libreria("@xterm/xterm"), libreria("@xterm/addon-unicode11")
        html = (QUI / "telaio.html").read_text().replace("@@DATI@@", base64.b64encode(self.dati).decode()).replace("@@COL@@", str(self.col)).replace("@@RIGHE@@", str(self.righe)).replace("@@TITOLO@@", titolo).replace("@@X@@", x.as_uri()).replace("@@U@@", u.as_uri())
        f = FUORI / ("%s.html" % nome); f.write_text(html)
        largo, alto = round(self.col * 8.43) + 48, self.righe * 18 + 73
        subprocess.run([str(SHELL), "--no-sandbox", "--allow-file-access-from-files", "--hide-scrollbars", "--force-device-scale-factor=%s" % scala, "--window-size=%d,%d" % (largo, alto), "--virtual-time-budget=8000", "--screenshot=%s" % (FUORI / ("%s.png" % nome)), f.as_uri()], capture_output=True, timeout=60)
        print("scatto", nome, (FUORI / ("%s.png" % nome)).stat().st_size)
    def chiudi(self):
        try: os.kill(self.pid, signal.SIGTERM)
        except ProcessLookupError: pass
        time.sleep(1)
        try: os.kill(self.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        os.close(self.fd)   # prima dell'attesa: su macOS chi esce aspetta che il terminale si svuoti
        try: os.waitpid(self.pid, 0)
        except ChildProcessError: pass
        self.r.chiudi()
