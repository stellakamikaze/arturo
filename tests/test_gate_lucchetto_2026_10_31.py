#!/usr/bin/env python3
"""GL01-GL11: un solo gate completo per macchina (bin/gate-lucchetto.sh, 31/10/2026, #4360).

Il 30-31/10 sul MacBook Air due tests/verifica-allineamento.sh in parallelo hanno dato rossi che da
soli passano. Il gate prende un lucchetto all'avvio: il secondo aspetta in fila e dice chi lo tiene.

GL01 lucchetto libero: si prende, "chi" porta il pid, si lascia all'uscita.
GL02 lucchetto preso: il secondo aspetta, nomina il pid di chi lo tiene, parte dopo.
GL03 lucchetto rimasto da un gate che non gira più: si toglie e si prende.
GL04 attesa scaduta: rosso, col pid di chi lo tiene.
GL05 lasciare non toglie il lucchetto di un altro gate.
GL06 il gate prende il lucchetto prima della cartella di prova e lo lascia all'uscita.
GL07 un lucchetto senza "chi": vecchio di oltre un minuto si toglie e si prende, appena creato resta
     (1/11/2026).
GL08 una cartella con altri file non è un lucchetto: il gate esce rosso e non la tocca (1/11/2026).
GL09 tre gate insieme (27/11/2026, #4427, F02 della review del 1/11): uno tiene il lucchetto e muore con
     kill -9, due aspettano. Il primo arrivato toglie il lucchetto morto, con un `mv` lento (una funzione
     bash che copre il comando); il secondo arriva mentre il primo lo toglie. Dal 5/12/2026 c'è la fila:
     entra prima il primo arrivato, poi il secondo. Mai due gate dentro insieme, e alla fine niente
     lucchetto, niente fila e niente cartella .morto.
GL10 la fila (5/12/2026): un gate tiene il lucchetto, A arriva e riprova ogni 1,5 secondi, B arriva dopo e
     riprova ogni 0,1. Entra prima A. Senza la fila entrava B, che riprova più spesso: il lucchetto non era
     equo.
GL11 la fila non si può creare (un file al suo posto, 6/12/2026): il gate esce rosso col motivo. Sul lucchetto
     di b2d4d82 girava all'infinito in silenzio.

Veleno interno: GL02 e GL04 girano anche contro un lucchetto finto che non blocca, e devono dare
rosso col loro codice. GL07 gira contro il lucchetto senza la condizione dell'età, e GL08 contro
il lucchetto di e80e43d, che toglieva le cartelle con rm -rf: devono dare rosso. GL09 gira contro il
lucchetto senza fila che non rilegge "chi" dopo il mv, GL10 contro il lucchetto senza fila: devono dare
rosso. Sulla base 5122a03 è rosso GL06: il gate non aveva il lucchetto.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CASI = [f"GL{n:02d}" for n in range(1, 12)]
DISCRIMINANTI = ["GL06"]
BASH = shutil.which("bash") or "bash"
FINTO = """
GATE_LUCCHETTO_DIR=""
gate_lucchetto_prendi() { mkdir -p "$1"; printf '%s, dalle 00:00:00, finto\\n' "$$" > "$1/chi"; GATE_LUCCHETTO_DIR=$1; }
gate_lucchetto_lascia() { rm -rf "$GATE_LUCCHETTO_DIR"; }
"""


def bash(script: Path, corpo: str, env_extra: dict[str, str] | None = None, timeout: int = 60):
    import os
    env = {**os.environ, "ARTURO_GATE_PASSO": "0.2", **(env_extra or {})}
    return subprocess.run([BASH, "-c", f'source "{script.as_posix()}"\n{corpo}'], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env, timeout=timeout)


def tenitore(script: Path, lucchetto: Path, secondi: float):
    """Un gate finto che prende il lucchetto e lo tiene per `secondi`. Ritorna (processo, pid bash)."""
    p = subprocess.Popen([BASH, "-c", f'source "{script.as_posix()}"\n'
                          f'gate_lucchetto_prendi "{lucchetto.as_posix()}" tenitore || exit 1\n'
                          f'trap gate_lucchetto_lascia EXIT\necho "PRESO $$"\nsleep {secondi}\n'],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    riga = p.stdout.readline().strip()
    assert riga.startswith("PRESO "), f"il tenitore non ha preso il lucchetto: {riga!r} {p.stderr.read()!r}"
    return p, riga.split()[1]


def caso_gl02(script: Path, tmp: Path) -> str | None:
    lucchetto = tmp / "gl02.lucchetto"
    p, pid = tenitore(script, lucchetto, 3)
    try:
        t0 = time.monotonic()
        r = bash(script, f'gate_lucchetto_prendi "{lucchetto.as_posix()}" secondo && cat "{lucchetto.as_posix()}/chi"')
        durata = time.monotonic() - t0
    finally:
        p.wait(timeout=30)
    if r.returncode != 0:
        return f"GL02 il secondo gate non ha preso il lucchetto: rc={r.returncode} {r.stderr!r}"
    if f"pid {pid}" not in r.stderr:
        return f"GL02 il secondo gate non dice chi tiene il lucchetto (pid {pid}): {r.stderr!r}"
    if durata < 1.5:
        return f"GL02 il secondo gate non ha aspettato: partito dopo {durata:.1f}s col primo ancora acceso"
    if "secondo" not in r.stdout:
        return f"GL02 dopo l'attesa il lucchetto non è del secondo gate: {r.stdout!r}"
    return None


def caso_gl04(script: Path, tmp: Path) -> str | None:
    lucchetto = tmp / "gl04.lucchetto"
    p, pid = tenitore(script, lucchetto, 4)
    try:
        r = bash(script, f'gate_lucchetto_prendi "{lucchetto.as_posix()}" secondo', {"ARTURO_GATE_ATTESA": "1"})
    finally:
        p.wait(timeout=30)
    if r.returncode == 0:
        return "GL04 con l'attesa scaduta il secondo gate parte lo stesso"
    if "FAIL" not in r.stderr or f"pid {pid}" not in r.stderr:
        return f"GL04 l'attesa scaduta non dice chi tiene il lucchetto (pid {pid}): {r.stderr!r}"
    return None


def _vecchia(cartella: Path, minuti: int = 5) -> None:
    import os
    t = time.time() - minuti * 60
    os.utime(cartella, (t, t))


def caso_gl07(script: Path, tmp: Path) -> str | None:
    """Un lucchetto senza "chi": vecchio si toglie e si prende, appena fatto resta (1/11/2026)."""
    vecchio = tmp / "gl07a.lucchetto"
    vecchio.mkdir()
    _vecchia(vecchio)
    r = bash(script, f'gate_lucchetto_prendi "{vecchio.as_posix()}" nuovo && cat "{vecchio.as_posix()}/chi"',
             {"ARTURO_GATE_ATTESA": "5"})
    if r.returncode != 0 or "senza proprietario" not in r.stderr or "nuovo" not in r.stdout:
        return f"GL07 lucchetto vecchio senza proprietario non ripreso: rc={r.returncode} {r.stdout!r} {r.stderr!r}"
    fresco = tmp / "gl07b.lucchetto"
    fresco.mkdir()
    r = bash(script, f'gate_lucchetto_prendi "{fresco.as_posix()}" nuovo', {"ARTURO_GATE_ATTESA": "1"})
    if r.returncode == 0 or "FAIL" not in r.stderr or not fresco.is_dir():
        return f"GL07 un lucchetto appena creato senza chi è stato tolto: rc={r.returncode} {r.stderr!r}"
    return None


def caso_gl08(script: Path, tmp: Path) -> str | None:
    """Una cartella vera con altri file non è un lucchetto: il gate esce rosso e non la tocca."""
    cartella = tmp / "gl08.cartella"
    cartella.mkdir()
    (cartella / "importante.txt").write_text("lavoro\n", encoding="utf-8")
    _vecchia(cartella)
    r = bash(script, f'gate_lucchetto_prendi "{cartella.as_posix()}" nuovo', {"ARTURO_GATE_ATTESA": "3"})
    if not (cartella / "importante.txt").exists():
        return "GL08 il gate ha cancellato una cartella che non è un lucchetto"
    if r.returncode == 0:
        return f"GL08 il gate parte su una cartella che non è un lucchetto: {r.stderr!r}"
    return None


def caso_gl09(script: Path, tmp: Path) -> str | None:
    """Tre gate: uno tiene il lucchetto e muore, due tolgono lo stesso lucchetto morto (F02)."""
    import os
    lucchetto = tmp / "gl09.lucchetto"
    registro = tmp / "gl09.registro"
    segnale = tmp / "gl09.segnale"
    L, R, S = lucchetto.as_posix(), registro.as_posix(), segnale.as_posix()
    # Il gate che tiene: prende il lucchetto e diventa `sleep` con lo stesso pid, così kill -9 lo uccide
    # senza trap. Il suo "chi" resta con un pid che non gira più.
    tiene = subprocess.Popen([BASH, "-c", f'source "{script.as_posix()}"\n'
                              f'gate_lucchetto_prendi "{L}" tiene || exit 1\necho "PRESO $$"\nexec sleep 60\n'],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    riga = tiene.stdout.readline().strip()
    if not riga.startswith("PRESO "):
        tiene.kill()
        return f"GL09 il primo gate non ha preso il lucchetto: {riga!r}"

    def dentro(nome: str, secondi: float) -> str:
        return (f'gate_lucchetto_prendi "{L}" {nome} || exit 1\necho "DENTRO {nome}" >> "{R}"\n'
                f'sleep {secondi}\necho "FUORI {nome}" >> "{R}"\ngate_lucchetto_lascia\n')

    # Il secondo gate: il suo primo mv segnala e aspetta, così il terzo toglie il lucchetto morto prima di lui.
    lento = (f'mv() {{ if [ ! -e "{S}" ]; then : > "{S}"; sleep 1.5; fi; command mv "$@"; }}\n'
             + dentro("secondo", 0.5))
    env = {**os.environ, "ARTURO_GATE_PASSO": "0.2", "ARTURO_GATE_ATTESA": "30"}
    secondo = terzo = None
    try:
        secondo = subprocess.Popen([BASH, "-c", f'source "{script.as_posix()}"\n{lento}'], env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        time.sleep(0.5)
        subprocess.run([BASH, "-c", f"kill -9 {riga.split()[1]}"], capture_output=True)
        tiene.wait(timeout=10)
        t0 = time.monotonic()
        while not segnale.exists():
            if time.monotonic() - t0 > 10:
                return "GL09 il secondo gate non ha provato a togliere il lucchetto morto"
            time.sleep(0.05)
        terzo = subprocess.Popen([BASH, "-c", f'source "{script.as_posix()}"\n' + dentro("terzo", 3)], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        _out2, err2 = secondo.communicate(timeout=40)
        _out3, err3 = terzo.communicate(timeout=40)
    finally:
        for proc in (tiene, secondo, terzo):
            if proc and proc.poll() is None:
                proc.kill()
    if secondo.returncode != 0 or terzo.returncode != 0:
        return (f"GL09 un gate in attesa non ha preso il lucchetto: rc {secondo.returncode} {terzo.returncode} "
                f"{err2!r} {err3!r}")
    righe = registro.read_text(encoding="utf-8").split() if registro.exists() else []
    atteso = ["DENTRO", "secondo", "FUORI", "secondo", "DENTRO", "terzo", "FUORI", "terzo"]
    if righe != atteso:
        return f"GL09 due gate dentro insieme, o nell'ordine sbagliato: {' '.join(righe)!r} ({err2!r})"
    resti = [x.name for x in tmp.iterdir() if x.name.startswith("gl09.lucchetto")]
    if resti:
        return f"GL09 alla fine restano lucchetti, fila o cartelle .morto: {resti}"
    return None


def caso_gl10(script: Path, tmp: Path) -> str | None:
    """La fila: entra prima chi è arrivato prima, anche se riprova meno spesso (5/12/2026)."""
    import os
    lucchetto = tmp / "gl10.lucchetto"
    registro = tmp / "gl10.registro"
    L, R = lucchetto.as_posix(), registro.as_posix()
    p, _pid = tenitore(script, lucchetto, 2.5)

    def gate(nome: str, passo: str):
        corpo = (f'source "{script.as_posix()}"\ngate_lucchetto_prendi "{L}" {nome} || exit 1\n'
                 f'echo "DENTRO {nome}" >> "{R}"\nsleep 0.3\ngate_lucchetto_lascia\n')
        return subprocess.Popen([BASH, "-c", corpo], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8", env={**os.environ, "ARTURO_GATE_PASSO": passo,
                                                       "ARTURO_GATE_ATTESA": "30"})
    a = b = None
    try:
        a = gate("A", "1.5")
        time.sleep(0.4)
        b = gate("B", "0.1")
        _, err_a = a.communicate(timeout=40)
        _, err_b = b.communicate(timeout=40)
    finally:
        for proc in (p, a, b):
            if proc and proc.poll() is None:
                proc.kill()
        p.wait(timeout=30)
    if a.returncode != 0 or b.returncode != 0:
        return f"GL10 un gate in fila non ha preso il lucchetto: rc {a.returncode} {b.returncode} {err_a!r} {err_b!r}"
    righe = registro.read_text(encoding="utf-8").split() if registro.exists() else []
    if righe != ["DENTRO", "A", "DENTRO", "B"]:
        return f"GL10 il gate arrivato dopo passa avanti: {' '.join(righe)!r}"
    resti = [x.name for x in tmp.iterdir() if x.name.startswith("gl10.lucchetto")]
    if resti:
        return f"GL10 alla fine restano lucchetti o fila: {resti}"
    return None


def caso_gl11(script: Path, tmp: Path) -> str | None:
    """Una fila che non si può creare (un file al suo posto): rosso col motivo, mai un giro infinito."""
    lucchetto = tmp / "gl11.lucchetto"
    Path(f"{lucchetto}.fila").write_text("non una cartella\n", encoding="utf-8")
    try:
        r = bash(script, f'gate_lucchetto_prendi "{lucchetto.as_posix()}" bloccato', timeout=40)
    except subprocess.TimeoutExpired:
        return "GL11 con la fila impossibile il gate gira senza fine"
    if r.returncode == 0 or "fila" not in r.stderr:
        return f"GL11 con la fila impossibile: rc={r.returncode} {r.stderr[-200:]!r}"
    return None


def prova_script(script: Path) -> list[str]:
    rossi: list[str] = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        # GL01
        l1 = tmp / "gl01.lucchetto"
        r = bash(script, f'gate_lucchetto_prendi "{l1.as_posix()}" primo || exit 9\n'
                         f'cat "{l1.as_posix()}/chi"; echo "PID $$"\ngate_lucchetto_lascia\n'
                         f'[ -e "{l1.as_posix()}" ] && echo RESTA || echo TOLTO')
        righe = r.stdout.split("\n")
        pid = next((x.split()[1] for x in righe if x.startswith("PID ")), "?")
        if r.returncode != 0 or not r.stdout.startswith(f"{pid},") or "TOLTO" not in r.stdout:
            rossi.append(f"GL01 lucchetto libero: rc={r.returncode} {r.stdout!r} {r.stderr!r}")
        # GL02
        e = caso_gl02(script, tmp)
        if e:
            rossi.append(e)
        # GL03: un pid che non gira (un bash già uscito)
        morto = subprocess.run([BASH, "-c", "echo $$"], capture_output=True, text=True).stdout.strip()
        l3 = tmp / "gl03.lucchetto"
        l3.mkdir()
        (l3 / "chi").write_text(f"{morto}, dalle 03:00:00, gate spento\n", encoding="utf-8")
        r = bash(script, f'gate_lucchetto_prendi "{l3.as_posix()}" nuovo && cat "{l3.as_posix()}/chi"',
                 {"ARTURO_GATE_ATTESA": "5"})
        if r.returncode != 0 or "nuovo" not in r.stdout or "non gira più" not in r.stderr:
            rossi.append(f"GL03 lucchetto rimasto: rc={r.returncode} {r.stdout!r} {r.stderr!r}")
        # GL04
        e = caso_gl04(script, tmp)
        if e:
            rossi.append(e)
        # GL05: il lucchetto di un altro gate resta
        l5 = tmp / "gl05.lucchetto"
        l5.mkdir()
        (l5 / "chi").write_text("1, dalle 05:00:00, altro gate\n", encoding="utf-8")
        r = bash(script, f'GATE_LUCCHETTO_DIR="{l5.as_posix()}"\ngate_lucchetto_lascia')
        if not (l5 / "chi").exists():
            rossi.append("GL05 lasciare ha tolto il lucchetto di un altro gate")
        for caso in (caso_gl07, caso_gl08, caso_gl09, caso_gl10, caso_gl11):
            e = caso(script, tmp)
            if e:
                rossi.append(e)
    return rossi


def prova_gate(testo: str) -> str | None:
    righe = testo.splitlines()
    try:
        sorgente = next(i for i, x in enumerate(righe) if "gate-lucchetto.sh" in x and x.lstrip().startswith("source"))
        prende = next(i for i, x in enumerate(righe) if x.lstrip().startswith("gate_lucchetto_prendi"))
        fixture = next(i for i, x in enumerate(righe) if x.startswith("FIXTURE=$(mktemp"))
        home = next(i for i, x in enumerate(righe) if x.startswith('HOME="$FIXTURE'))
    except StopIteration:
        return "GL06 il gate non prende il lucchetto (manca source di bin/gate-lucchetto.sh o gate_lucchetto_prendi)"
    if not sorgente < prende < fixture < home:
        return "GL06 il gate prende il lucchetto dopo aver cambiato cartella di prova o HOME"
    trappole = [x for x in righe[fixture:fixture + 3] if x.startswith("trap ") and "EXIT" in x]
    if not trappole or "gate_lucchetto_lascia" not in trappole[0]:
        return "GL06 la trap EXIT dopo la cartella di prova non lascia il lucchetto"
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    argomenti = parser.parse_args()
    repo = Path(argomenti.repo)
    if argomenti.baseline_ref:
        vecchio = subprocess.run(["git", "-C", str(repo), "show", f"{argomenti.baseline_ref}:tests/verifica-allineamento.sh"],
                                 capture_output=True, text=True, encoding="utf-8", check=True).stdout
        e = prova_gate(vecchio)
        codici = [e.split()[0]] if e else []
        assert codici == DISCRIMINANTI, f"baseline non discriminante: rossi {codici}, attesi {DISCRIMINANTI}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    rossi = prova_script(repo / "bin" / "gate-lucchetto.sh")
    e = prova_gate((repo / "tests" / "verifica-allineamento.sh").read_text(encoding="utf-8"))
    if e:
        rossi.append(e)
    # Veleno: un lucchetto che non blocca deve far rosso GL02 e GL04.
    with tempfile.TemporaryDirectory() as t:
        finto = Path(t) / "gate-lucchetto.sh"
        finto.write_text(FINTO, encoding="utf-8")
        tmp = Path(t)
        for codice, caso in (("GL02", caso_gl02), ("GL04", caso_gl04)):
            esito = caso(finto, tmp)
            if not esito or not esito.startswith(codice):
                rossi.append(f"{codice} veleno: col lucchetto finto il caso resta verde ({esito!r})")
        vero = (repo / "bin" / "gate-lucchetto.sh").read_text(encoding="utf-8")
        senza_eta = Path(t) / "senza-eta.sh"
        condizione = ' && [[ -n "$(find "$dir" -maxdepth 0 -mmin +1 2>/dev/null)" ]]'
        assert condizione in vero, "GL07 veleno: la condizione dell'età non c'è più nel lucchetto"
        senza_eta.write_text(vero.replace(condizione, ""), encoding="utf-8")
        vecchio = Path(t) / "vecchio.sh"
        vecchio.write_bytes(subprocess.run(["git", "-C", str(repo), "show", "e80e43d:bin/gate-lucchetto.sh"],
                                           capture_output=True, check=True).stdout)
        # GL10: senza fila riprova chiunque, e chi riprova più spesso passa avanti.
        senza_fila = Path(t) / "senza-fila.sh"
        turno = ('if [[ "$primo" == "$GATE_LUCCHETTO_BIGLIETTO" ]] && mkdir "$dir" 2>/dev/null; then',
                 'if [[ "$primo" != "$GATE_LUCCHETTO_BIGLIETTO" ]]; then')
        assert all(x in vero for x in turno), "GL10 veleno: il lucchetto non controlla più il turno della fila"
        sf = vero.replace(turno[0], 'if mkdir "$dir" 2>/dev/null; then').replace(turno[1], "if false; then")
        senza_fila.write_text(sf, encoding="utf-8")
        # GL09: senza fila e senza rileggere "chi" dopo il mv, il secondo toglie il lucchetto vivo del terzo.
        cieco = Path(t) / "cieco.sh"
        rilegge = 'ora=$(cat "$morto/chi" 2>/dev/null || true)'
        assert rilegge in vero, "GL09 veleno: il lucchetto non rilegge più chi dopo il mv"
        cieco.write_text(sf.replace(rilegge, 'ora=$letto'), encoding="utf-8")
        for codice, caso, rotto in (("GL07", caso_gl07, senza_eta), ("GL08", caso_gl08, vecchio),
                                    ("GL09", caso_gl09, cieco), ("GL10", caso_gl10, senza_fila)):
            prova = Path(t) / f"veleno-{codice}"
            prova.mkdir()
            esito = caso(rotto, prova)
            if not esito or not esito.startswith(codice):
                rossi.append(f"{codice} veleno: col lucchetto rotto il caso resta verde ({esito!r})")
    for r in rossi:
        print("ROSSO", r)
    print(f"lucchetto del gate: {len(CASI) - len({r.split()[0] for r in rossi})}/{len(CASI)} casi verdi, veleno provato")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
