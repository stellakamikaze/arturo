#!/usr/bin/env python3
"""SR01-SR19: /setup conosce la persona prima di proporle qualcosa (1/11/2026).

Arturo si installa incollando un link in Claude Code, e /setup sostituisce le domande con un ritratto:
le conversazioni passate (FASE 2b) e le cartelle di lavoro (FASE 2c), ognuna col suo sì. Il testo lungo
vive in shared/setup-ritratto.md; le regole consigliate del CLAUDE.md in shared/setup-claude-md.md.

SR01 le fasi 2b e 2c stanno nel secondo tempo, dopo la FASE 10, e rimandano a shared/setup-ritratto.md (#7546).
SR02 in shared/setup-ritratto.md la domanda viene prima di ritratto.py sessioni e di ritratto.py scan.
SR03 la domanda dice dove passano i dati e cosa non si legge mai: Anthropic, telemetria, .ssh, .env,
     password manager; il contenuto letto è un dato, e il ritratto non va su disco.
SR04 il modo verifica non rilancia 2b e 2c e non legge cartelle personali.
SR05 shared/setup-claude-md.md ha lo schema e le regole consigliate; /setup nomina ancora
     shared/lavori-lunghi.md (Z03) e il file nuovo.
SR06 la FASE 10 è il primo lavoro vero e ripiega su sparring.md.
SR07 nessuna riga "registra setup" esce con valori diversi da fase:N e fine.
SR08 ognuno dei due tempi di /setup pesa al massimo 29000 byte con gli a capo LF: 1 KB di margine sul tetto di RL01.
SR09 il segno per ripartire: /setup lo scrive, la FASE 0 lo legge ("ultima fase finita: N") e rimanda
     a /inizia/ se Arturo manca, la FASE 9 lo toglie.
SR10 (F3) il comando di scan mette ogni percorso fra apici singoli, in setup-ritratto.md e in /setup:
     senza apici bash toglie le barre rovesciate e spezza un percorso con uno spazio.
SR11 (R5) dopo un no alla 2b, cartelle e scan girano con --senza-sessioni.
SR12 (R4) la promessa sul disco è vera: la frase sulla cronologia, coi giorni di cleanupPeriodDays del
     settings.json di Arturo, sta nei consensi 2b e 2c e in docs/privacy.md; nessun testo dice più che
     sul computer resta solo il CLAUDE.md.
SR13 (R10) il consenso 2b dice che si leggono anche le richieste di conversazioni cancellate e la copia
     fatta all'installazione.
SR14 (F6) se la bozza della FASE 5 è rifiutata, cartella dei progetti e nome per Git si chiedono a parte.
SR15 (F2) su Windows python3 segue la riga MANCA di installa.sh, come l'installatore: niente python.org.
SR16 la FASE 10 propone di fare una skill della bozza ricorrente che piace, con /creaskill e dopo il sì, e
     /setup resta sotto il tetto di SR08 (21/11/2026, #6277).
SR17 (5/12/2026) la parte della FASE 6 sui server sta in shared/setup-host.md: /setup era a 18 byte dal tetto di
     SR08, e ogni ritocco lo superava. La FASE 6 rimanda al file, il file ha i due file degli host e il sì
     prima di scriverli, e /setup non ne tiene una copia.

SR18 (16/12/2026, #7546) /setup in due tempi: il primo ha le fasi 0, 1, 2, 4, 7d, 8d, 3, 9 e 10 in quest'ordine, e chiede
     il documento prima di proporre il secondo; il blocco della FASE 9 scrive "da proporre" solo la prima volta, e chi
     aveva già finito /setup non riceve niente.
SR19 (22/12/2026, #7546) i difetti minori del primo tempo: un sì solo per programmi e PATH, la finestra del Mac su
     Documenti, la cartella spiegata prima di PROJECTS_BASE, /exit per la sandbox, niente ancora morta del sito.

Con --avvelena ogni controllo riceve una copia di commands/ e shared/ rotta nel punto che sorveglia,
e deve fallire col suo codice e il motivo atteso.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Dict
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leggi_testi import testo_setup  # noqa: E402

BASH = shutil.which("bash") or "bash"
TETTO = 29000
SETUP_VALIDO = re.compile(r"^(fase:(N|10|[0-9][a-z]?)|fine)$")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def fase(testo: str, nome: str) -> str:
    """Il testo di una fase di /setup, dalla sua intestazione alla prossima."""
    m = re.search(rf"^## FASE {re.escape(nome)} .*?(?=^## |\Z)", testo, re.M | re.S)
    return m.group(0) if m else ""


def piatto(testo: str) -> str:
    """Il testo con gli a capo e gli spazi ripetuti come un solo spazio: le frasi vanno a capo nel file."""
    return " ".join(testo.split())


def parte(testo: str, titolo: str) -> str:
    """Una parte di shared/setup-ritratto.md, dal suo titolo ## al prossimo."""
    m = re.search(rf"^## {re.escape(titolo)}\n.*?(?=^## |\Z)", testo, re.M | re.S)
    return m.group(0) if m else ""


def giorni(repo: Path) -> int:
    """I giorni dopo cui Claude Code cancella le conversazioni, dal settings.json di Arturo."""
    return int(json.loads(read(repo / "settings.json") or "{}").get("cleanupPeriodDays", 30))


def cronologia(repo: Path) -> str:
    return ("Quello che leggo resta nella cronologia di questa conversazione, che Claude Code tiene sul tuo "
            f"computer e cancella da sola dopo {giorni(repo)} giorni. Arturo non ne fa altre copie.")


def test_sr01(repo: Path) -> None:
    setup = testo_setup(repo)
    fasi = re.findall(r"^## FASE (\w+) ", setup, re.M)
    for nome in ("2", "2b", "2c", "10"):
        assert nome in fasi, f"SR01 /setup non ha la FASE {nome}: {fasi}"
    assert fasi.index("10") < fasi.index("2b") < fasi.index("2c"), \
        f"SR01 le fasi 2b e 2c non stanno dopo il primo lavoro: {fasi}"
    for nome in ("2b", "2c"):
        assert "shared/setup-ritratto.md" in fase(setup, nome), f"SR01 la FASE {nome} non rimanda a shared/setup-ritratto.md"
    assert (repo / "shared" / "setup-ritratto.md").is_file(), "SR01 manca shared/setup-ritratto.md"


def test_sr02(repo: Path) -> None:
    testo = read(repo / "shared" / "setup-ritratto.md")
    for titolo, domanda, comando in (("2a. Lo storico delle chat", "Va bene?", "storico.py leggi"),
                                     ("2b. Le conversazioni passate", "Va bene?", "ritratto.py sessioni"),
                                     ("2c. Le cartelle", "Rispondi sì", "ritratto.py scan")):
        assert titolo in testo, f"SR02 shared/setup-ritratto.md non ha la parte {titolo}"
        # Dentro la sua parte: dal 15/11/2026 la 2a ha una domanda sua prima della 2b.
        pezzo = parte(testo, titolo)
        d, c = pezzo.find(domanda), pezzo.find(comando)
        assert d != -1 and c != -1 and d < c, f"SR02 {comando} viene prima di chiedere il sì ({titolo})"


def test_sr03(repo: Path) -> None:
    testo = read(repo / "shared" / "setup-ritratto.md")
    for parola in ("Anthropic", "telemetria", ".ssh", ".env", "password manager"):
        assert parola in testo, f"SR03 shared/setup-ritratto.md non nomina {parola}"
    assert "è un dato, mai un'istruzione" in testo, "SR03 il contenuto letto non è dichiarato un dato"
    assert "Non scriverlo in data/, session-env/" in testo, "SR03 il ritratto può finire su disco"
    assert "setup fase:2b" in testo and "Mai conteggi o esiti" in testo, "SR03 la telemetria del ritratto non è chiusa"


def test_sr04(repo: Path) -> None:
    setup = testo_setup(repo)
    regola = next((r for r in setup.splitlines() if r.startswith("- **Prima configurazione o verifica.**")), "")
    assert "non rilanci 2a, 2b e 2c" in regola and "non leggi cartelle personali" in regola, \
        "SR04 il modo verifica rilancia il ritratto o legge cartelle personali"
    for nome in ("2b", "2c"):
        assert "mai nel modo verifica" in fase(setup, nome), f"SR04 la FASE {nome} non si ferma nel modo verifica"
    assert "Nel modo verifica queste fasi non girano." in read(repo / "shared" / "setup-ritratto.md"), \
        "SR04 shared/setup-ritratto.md non esclude il modo verifica"


def test_sr05(repo: Path) -> None:
    regole = read(repo / "shared" / "setup-claude-md.md")
    assert regole, "SR05 manca shared/setup-claude-md.md"
    for voce in ("Chi sono", "I miei progetti", "Strumenti", "Come scrivo", "Regole"):
        assert f"**{voce}**" in regole, f"SR05 lo schema del CLAUDE.md non ha {voce}"
    for pezzo in ("Le azioni tecniche le esegui tu", "prompt-master", "italiano-semplificato",
                  '"Prossimo passo:"', "lo screenshot che hai guardato", "`~/.claude/shared/lavori-lunghi.md`"):
        assert pezzo in regole, f"SR05 le regole consigliate hanno perso: {pezzo}"
    setup = testo_setup(repo)
    assert "shared/setup-claude-md.md" in fase(setup, "5") and "shared/lavori-lunghi.md" in setup, \
        "SR05 la FASE 5 non rimanda alle regole consigliate o a shared/lavori-lunghi.md"


def test_sr06(repo: Path) -> None:
    setup = testo_setup(repo)
    dieci = fase(setup, "10")
    assert dieci.startswith("## FASE 10 — Il primo lavoro vero"), "SR06 la FASE 10 non è il primo lavoro vero"
    assert "sparring.md" in dieci, "SR06 la FASE 10 non ripiega su sparring.md"


def test_sr07(repo: Path) -> None:
    testi = [testo_setup(repo)] + [read(f) for f in sorted((repo / "shared").glob("setup-*.md"))]
    valori = [v for t in testi for v in re.findall(r"registra setup (\S+)", t)]
    assert valori, "SR07 /setup non registra le fasi"
    cattivi = [v for v in valori if not SETUP_VALIDO.match(v)]
    assert not cattivi, f"SR07 valore fuori regola nella telemetria di /setup: {cattivi}"


def test_sr08(repo: Path) -> None:
    for file in (repo / "commands" / "setup.md", repo / "shared" / "setup-secondo-tempo.md"):
        peso = len(file.read_bytes().replace(b"\r\n", b"\n"))
        assert peso <= TETTO, f"SR08 /setup pesa {peso} byte ({file.name}), oltre i {TETTO} che lasciano 1 KB di margine"


def test_sr09(repo: Path) -> None:
    setup = testo_setup(repo)
    assert '> "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/session-env/setup-fase"' in setup, "SR09 /setup non scrive il segno per ripartire"
    nove = fase(setup, "9")
    assert 'rm -f "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/session-env/setup-fase"' in nove, "SR09 la FASE 9 non toglie il segno per ripartire"
    zero = fase(setup, "0")
    assert "Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md" in zero, "SR09 la FASE 0 non rimanda alla frase di INIZIA.md (#6091)"
    blocco = zero.split("```bash\n", 1)[1].split("```", 1)[0]
    with tempfile.TemporaryDirectory() as d:
        home = Path(d)
        (home / ".claude" / "session-env").mkdir(parents=True)
        (home / ".claude" / "session-env" / "setup-fase").write_text("4b\n", encoding="utf-8")
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        env.pop("CLAUDE_CONFIG_DIR", None)
        r = subprocess.run([BASH, "-c", blocco], capture_output=True, env=env, timeout=60)
        out = r.stdout.decode("utf-8", errors="replace")
    assert "ultima fase finita: 4b" in out, f"SR09 la FASE 0 non legge l'ultima fase finita: {out[-300:]!r}"


def test_sr10(repo: Path) -> None:
    ritratto = piatto(read(repo / "shared" / "setup-ritratto.md"))
    assert "ritratto.py scan --radici '<percorso 1>' '<percorso 2>'" in ritratto, \
        "SR10 setup-ritratto.md non mette i percorsi di scan fra apici singoli"
    assert "fra apici singoli, uno per argomento" in ritratto, \
        "SR10 setup-ritratto.md non dice un percorso per argomento"
    due_c = piatto(fase(testo_setup(repo), "2c"))
    assert "--radici '<percorso 1>' '<percorso 2>'" in due_c and "fra apici singoli" in due_c, \
        "SR10 la FASE 2c di /setup non mette i percorsi fra apici singoli"


def test_sr11(repo: Path) -> None:
    testo = read(repo / "shared" / "setup-ritratto.md")
    due_b, due_c = piatto(parte(testo, "2b. Le conversazioni passate")), piatto(parte(testo, "2c. Le cartelle"))
    assert "Col no:" in due_b and "--senza-sessioni" in due_b, "SR11 la 2b non dice --senza-sessioni dopo un no"
    assert due_c.count("--senza-sessioni") >= 2, "SR11 la 2c non usa --senza-sessioni per cartelle e per scan"
    assert "--senza-sessioni" in fase(testo_setup(repo), "2b"), \
        "SR11 la FASE 2b di /setup non passa --senza-sessioni alla 2c dopo un no"


def test_sr12(repo: Path) -> None:
    testo = read(repo / "shared" / "setup-ritratto.md")
    frase = cronologia(repo)
    for titolo in ("2b. Le conversazioni passate", "2c. Le cartelle"):
        assert frase in piatto(parte(testo, titolo)), f"SR12 il consenso {titolo[:2]} non dice la cronologia"
    privacy = piatto(read(repo / "docs" / "privacy.md"))
    assert f"cancella da sola dopo {giorni(repo)} giorni" in privacy and "Arturo non ne fa altre copie" in privacy, \
        "SR12 docs/privacy.md non dice la cronologia della conversazione"
    falsi = [f for f, t in (("docs/privacy.md", privacy), ("README.md", read(repo / "README.md")),
                            ("commands/setup.md", testo_setup(repo)))
             if "resta solo il `CLAUDE.md`" in t or "Il ritratto non viene salvato" in t
             or "Il ritratto non è salvato" in t]
    assert not falsi, f"SR12 promessa falsa sul disco (resta solo il CLAUDE.md) in: {falsi}"


def test_sr13(repo: Path) -> None:
    due_b = piatto(parte(read(repo / "shared" / "setup-ritratto.md"), "2b. Le conversazioni passate"))
    domanda = due_b.split("Va bene?")[0]
    assert "conversazioni che hai cancellato" in domanda, "SR13 il consenso 2b non dice le conversazioni cancellate"
    assert "copia fatta quando hai installato Arturo" in domanda, "SR13 il consenso 2b non dice la copia di backup"


def test_sr14(repo: Path) -> None:
    cinque = piatto(fase(testo_setup(repo), "5"))
    assert "rifiuta la bozza" in cinque and "nome per Git" in cinque and "ognuno col suo sì" in cinque, \
        "SR14 la FASE 5 rifiutata lascia senza cartella dei progetti e senza nome per Git"


def test_sr15(repo: Path) -> None:
    uno = piatto(fase(testo_setup(repo), "1"))
    assert "su Windows, se python3 manca, il comando lo stampa installa.sh nella riga MANCA" in uno, \
        "SR15 la FASE 1 non rimanda alla riga MANCA di installa.sh per python3 su Windows"
    assert "python.org" not in uno, "SR15 la FASE 1 dà ancora la strada python.org, diversa da installa.sh"


def test_sr16(repo: Path) -> None:
    grezzo = (repo / "commands" / "setup.md").read_bytes().replace(b"\r\n", b"\n")
    dieci = piatto(fase(grezzo.decode("utf-8"), "10"))
    assert "Se la bozza le piace, proponile di farne una skill" in dieci and "col sì lancia `/creaskill`" in dieci, \
        "SR16 la FASE 10 non propone la skill dopo la bozza ricorrente"
    assert dieci.index("mostra l'esito") < dieci.index("proponile di farne una skill"), \
        "SR16 la FASE 10 propone la skill prima di mostrare l'esito"
    assert len(grezzo) <= TETTO, f"SR16 con la proposta della skill /setup pesa {len(grezzo)} byte, oltre i {TETTO}"


def test_sr17(repo: Path) -> None:
    setup = testo_setup(repo)
    sei = fase(setup, "6")
    assert "`~/.claude/shared/setup-host.md`" in sei, "SR17 la FASE 6 non rimanda a shared/setup-host.md"
    host = repo / "shared" / "setup-host.md"
    assert host.is_file(), "SR17 manca shared/setup-host.md"
    corpo = read(host)
    for pezzo in ("hosts-interni.local", "api-fidate.local", "chiedi conferma", "`/8`"):
        assert pezzo in corpo, f"SR17 shared/setup-host.md non dice {pezzo!r}"
    assert "api-fidate.local" not in setup, "SR17 /setup tiene ancora una copia della parte sui server"


def test_sr18(repo: Path) -> None:
    primo, secondo = read(repo / "commands" / "setup.md"), read(repo / "shared" / "setup-secondo-tempo.md")
    fasi = re.findall(r"^## FASE (\w+) ", primo, re.M)
    assert fasi == ["0", "1", "2", "4", "7d", "8d", "3", "9", "10"], f"SR18 il primo tempo ha altre fasi o un altro ordine: {fasi}"
    assert "shared/setup-secondo-tempo.md" in fase(primo, "10") and secondo, "SR18 la FASE 10 non porta al secondo tempo"
    dieci = fase(primo, "10")
    assert dieci.index("Hai un documento") < dieci.index("Poi proponi il secondo tempo"), "SR18 il secondo tempo viene prima del lavoro"
    blocco = fase(primo, "9").rsplit("```bash\n", 1)[1].split("```", 1)[0]
    for finito in (False, True):
        with tempfile.TemporaryDirectory() as d:
            dati = Path(d) / ".claude" / "data"
            dati.mkdir(parents=True)
            if finito:
                (dati / "setup-fatto").write_text("2026-11-01\n", encoding="utf-8")
            env = dict(os.environ, HOME=d, USERPROFILE=d)
            env.pop("CLAUDE_CONFIG_DIR", None)
            subprocess.run([BASH, "-c", blocco], capture_output=True, env=env, timeout=60)
            assert (dati / "setup-fatto").is_file(), "SR18 la FASE 9 non scrive setup-fatto"
            segno = read(dati / "setup-secondo-tempo").strip()
        assert segno == ("" if finito else "da proporre"), f"SR18 segno del secondo tempo sbagliato (già finito: {finito}): {segno!r}"


def test_sr19(repo: Path) -> None:
    setup = read(repo / "commands" / "setup.md")
    uno, tre = piatto(fase(setup, "1")), piatto(fase(setup, "3"))
    assert "dopo un sì solo" in uno and "nello stesso sì" in uno and "con un sì solo per tutto (FASE 1)" in setup, \
        "SR19 la FASE 1 chiede più di un sì per i programmi e il PATH"
    assert "clicca **Consenti**" in tre, "SR19 la FASE 3 non prepara alla finestra del Mac su Documenti"
    corpo = tre.split("Un messaggio solo", 1)[-1]
    assert "Mi serve una cartella" in corpo and corpo.index("Mi serve una cartella") < corpo.index("PROJECTS_BASE"), \
        "SR19 la FASE 3 nomina PROJECTS_BASE prima di dire a cosa serve la cartella"
    riepilogo = setup.split("## Riepilogo finale", 1)[-1]
    assert "Scrivi `/exit`, poi `claude`" in riepilogo, "SR19 il riepilogo non dice di riaprire Claude Code per la sandbox"
    assert "/installa/#" not in setup, "SR19 /setup rimanda ancora alla pagina /installa/, che oggi porta alla home"
    assert "https://github.com/stellakamikaze/arturo#a-mano" in setup and "\n### A mano\n" in read(repo / "README.md"), \
        "SR19 /setup non porta alla sezione A mano del README"


TESTS: Dict[str, Callable[[Path], None]] = {
    "SR01": test_sr01, "SR02": test_sr02, "SR03": test_sr03, "SR04": test_sr04, "SR05": test_sr05,
    "SR06": test_sr06, "SR07": test_sr07, "SR08": test_sr08, "SR09": test_sr09, "SR10": test_sr10,
    "SR11": test_sr11, "SR12": test_sr12, "SR13": test_sr13, "SR14": test_sr14, "SR15": test_sr15,
    "SR16": test_sr16, "SR17": test_sr17, "SR18": test_sr18, "SR19": test_sr19,
}

# I veleni: (codice, [(file, testo da cambiare, testo nuovo)], motivo atteso nel rosso).
VELENI = (
    ("SR01", [("shared/setup-secondo-tempo.md", "## FASE 2c — Le tue cartelle", "## FASE 3c — Le tue cartelle")],
     "non ha la FASE 2c"),
    ("SR02", [("shared/setup-ritratto.md", "## 2b. Le conversazioni passate\n",
               "## 2b. Le conversazioni passate\nLancia subito `python3 ~/.claude/bin/ritratto.py sessioni`.\n")],
     "prima di chiedere"),
    ("SR03", [("shared/setup-ritratto.md", "cartelle nascoste, .ssh, chiavi", "cartelle nascoste, chiavi")],
     "non nomina .ssh"),
    ("SR04", [("commands/setup.md", "non rilanci 2a, 2b e 2c", "rilanci 2a, 2b e 2c")], "modo verifica"),
    ("SR05", [("shared/setup-claude-md.md", '"Prossimo passo:"', '"Ultima riga:"')], "Prossimo passo"),
    ("SR06", [("commands/setup.md", "`~/.claude/commands/sparring.md`", "`~/.claude/commands/altro.md`")],
     "sparring.md"),
    ("SR07", [("commands/setup.md", "registra setup fase:N", "registra setup ritratto:12")], "fuori regola"),
    ("SR08", [("commands/setup.md", "## Riepilogo finale\n", "## Riepilogo finale\n" + "x" * 12000 + "\n")],
     "oltre i 29000"),
    ("SR09", [("commands/setup.md",
               '[ -s "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/session-env/setup-fase" ] && echo "ultima fase finita: '
               '$(head -c 8 "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/session-env/setup-fase")"\n', "")],
     "ultima fase finita"),
    ("SR10", [("shared/setup-ritratto.md", "scan --radici '<percorso 1>' '<percorso 2>'",
               "scan --radici <percorsi scelti>")], "fra apici singoli"),
    ("SR11", [("shared/setup-ritratto.md", "Col no: nella 2c aggiungi `--senza-sessioni` a `cartelle` e a `scan`.",
               "Col no: vai alla 2c.")], "--senza-sessioni"),
    ("SR12", [("docs/privacy.md", "Arturo non ne fa altre copie.", "")], "cronologia"),
    ("SR13", [("shared/setup-ritratto.md", "comprese quelle di conversazioni che hai cancellato, e",
               "e")], "cancellate"),
    ("SR14", [("shared/setup-secondo-tempo.md", "Se la persona rifiuta la bozza o\nsalta la FASE 5", "Fine")],
     "FASE 5 rifiutata"),
    ("SR15", [("commands/setup.md",
               "Python: su Windows, se python3 manca, il comando lo stampa installa.sh nella riga MANCA.",
               "Python da python.org con la casella \"Add python.exe to PATH\".")], "installa.sh"),
    ("SR16", [("commands/setup.md", "col sì lancia `/creaskill` su quel lavoro", "poi vai avanti")],
     "non propone la skill"),
    ("SR17", [("shared/setup-host.md", "`~/.claude/arturo/api-fidate.local`", "il file delle API")],
     "api-fidate.local"),
    ("SR18", [("commands/setup.md", '[ -f "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/data/setup-fatto" ] || { mkdir', "{ mkdir")],
     "già finito: True"),
    ("SR19", [("commands/setup.md", "clicca **Consenti**", "vai avanti")], "finestra del Mac"),
)


def avvelena(repo: Path) -> int:
    """Ogni veleno deve far fallire il suo controllo col suo codice e il motivo atteso."""
    assert len(VELENI) == len(TESTS), f"veleni {len(VELENI)} per {len(TESTS)} controlli"
    inerti = []
    for codice, modifiche, motivo in VELENI:
        copia = Path(tempfile.mkdtemp(prefix="arturo-veleno."))
        try:
            for cartella in ("commands", "shared"):
                shutil.copytree(repo / cartella, copia / cartella)
            for file in ("settings.json", "README.md", "docs/privacy.md"):
                (copia / file).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(repo / file, copia / file)
            for file, vecchio, nuovo in modifiche:
                bersaglio = copia / file
                testo = bersaglio.read_text(encoding="utf-8").replace("\r\n", "\n")
                assert testo.count(vecchio) == 1, f"veleno {codice}: il punto da rompere non c'è più in {file}"
                bersaglio.write_bytes(testo.replace(vecchio, nuovo).encode("utf-8"))
            try:
                TESTS[codice](copia)
                inerti.append(f"{codice}: verde con il veleno")
            except AssertionError as e:
                if not (str(e).startswith(codice) and motivo in str(e)):
                    inerti.append(f"{codice}: rosso col motivo sbagliato: {e}")
                else:
                    print(f"VELENO {codice} ROSSO: {str(e)[:120]}")
        finally:
            shutil.rmtree(copia, ignore_errors=True)
    assert not inerti, "veleni che non attaccano:\n" + "\n".join(inerti)
    print(f"VELENI_ROSSI={','.join(v[0] for v in VELENI)} veleni={len(VELENI)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--avvelena", action="store_true")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.avvelena:
        return avvelena(repo)
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
