#!/usr/bin/env python3
"""CC06-CC10: il secondo giro sulle domande della terza sera del Computer Club (27/10/2026).

CC06 arturo sessione apre una finestra del terminale con /inizio sul progetto o sul todo, su Mac, Windows
     e Linux, sempre per argv. Il titolo del todo perde virgolette e caratteri che cmd legge; un nome di
     progetto vuoto si rifiuta; senza terminale resta il comando da lanciare a mano. Il pannello /dafare
     lo lancia col tasto o ("clicco e vado avanti").
CC07 arturo segnala stato dice a che punto sono le segnalazioni: in attesa, arrivate, corrette con la
     voce di NOVITA.md che cita "segnalazione n. X" ("quando faccio il segnale cosa succede?").
CC08 una segnalazione partita in differita tiene il suo numero: la copia passa da "in attesa" a "n. X".
CC09 prima di un ultracode il hook del prompt aggiunge costo e quota della finestra di 5 ore.
CC10 /proponi porta una tua skill come proposta, ripulita e dopo il sì; è nei comandi della telemetria,
     del server e nella privacy.
CC11 una correzione detta una volta vale per tutta la sessione ([0:01:09], #4099): arturo correzione la
     scrive per la sessione di CLAUDE_CODE_SESSION_ID, e torna a ogni messaggio (inject-now.sh), dopo
     una compattazione (session-start.sh) e nei subagenti; un'altra sessione non la vede. Come scriverla
     lo dice il metodo all'avvio: dal 9/12/2026 nessun promemoria a ogni messaggio. Appena scritta, chiede di
     cercare gli altri punti dello stesso lavoro che non la seguono (segnalazione 173, 29/12/2026).
CC12 prima di provarci Claude dice dove non arriva ([0:08:46]-[0:09:09], #4102): il brief di
     prompt-master ha la riga "Dove non arrivo:" con la parte che resta alla persona e quella che fa
     Claude al suo posto, vale anche quando la persona chiede solo se può aiutarla, e si omette per un
     lavoro che Claude sa fare.
CC13 arturo sessione dice "Aperta" solo se il terminale parte (review del 7/11/2026, finding 29): con
     osascript che esce 1 (permesso negato) esce 1, dice perché e mette il comando negli appunti.
     Su Windows il controllo è statico (i finti sono script sh). Sulla base 0b083f5 è rosso.
CC14 la correzione ricorda la skill in uso (21/11/2026, #6277): dopo l'apertura di una skill della persona
     (hooks/estensione-skill.py) `arturo correzione aggiungi` salva il campo `skill`, e elenco e blocco lo
     mostrano come "[skill: <nome>]". Una skill di Arturo, nessuna skill o un file .skill manomesso non
     lasciano il campo. Sulla base 9641c7c è rosso.
CC15 /proponi non chiama "tue" tutte le skill quando git non risponde (ALT-3, revisione del 10/11/2026): in una
     config senza git il blocco del Passo 1 esce con NON SO e non elenca nessuna skill.
CC16 la correzione ripetuta fra sessioni (revisione del 4/12/2026, rilievo n. 29): `arturo correzione aggiungi`
     conta le altre sessioni con una correzione dalle stesse parole e, da due in su, dice RIPETUTA e chiede di
     proporre la regola fissa. Una sola sessione prima, una correzione diversa o un file più vecchio dei giorni
     tenuti non bastano.

Sulla base 5bdec48 ogni controllo deve fallire con un AssertionError che comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def modulo(nome: str, file: str):
    spec = importlib.util.spec_from_file_location(nome, Path(__file__).with_name(file))
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def banco_telemetria():
    return modulo("telemetria_banco", "test_telemetria.py")


def stampa(lab, sistema: str, path: str, *argomenti: str, **ambiente: str):
    for k in ("TMUX", "ARTURO_TERMINALE"):  # chi lancia il banco può stare dentro tmux
        lab.env.pop(k, None)
    lab.env.update(ARTURO_SISTEMA=sistema, PATH=path, **ambiente)
    r = lab.arturo("sessione", *argomenti, "--stampa")
    assert r.returncode == 0, f"CC06 arturo sessione non risponde su {sistema}: {r.stdout!r} {r.stderr!r}"
    return json.loads(r.stdout)


def test_cc06(repo: Path) -> None:
    lab = banco_telemetria().Lab(repo)
    r = lab.arturo("todo", "aggiungi", 'Montare il "mixer" al 100% ^ poi', "--progetto", "libro")
    assert r.returncode == 0, f"CC06 todo di prova non creato: {r.stderr!r}"
    vuota = lab.dir / "vuota"
    vuota.mkdir()
    finti = lab.dir / "finti"
    finti.mkdir()
    for nome in ("gnome-terminal", "wt"):
        f = finti / nome
        f.write_text("#!/bin/sh\n", encoding="utf-8")
        f.chmod(0o755)

    mac = stampa(lab, "darwin", str(vuota), "--todo", "1")
    assert mac["prompt"] == "/inizio libro -- #1 Montare il mixer al 100 poi", f"CC06 prompt del todo: {mac['prompt']!r}"
    assert mac["argv"][0] == "osascript" and "do script (item 1 of argv)" in mac["argv"], \
        f"CC06 su Mac il comando non passa come argomento: {mac['argv']}"
    assert mac["argv"][-1].endswith("&& claude '/inizio libro -- #1 Montare il mixer al 100 poi'"), \
        f"CC06 su Mac il comando non è quotato: {mac['argv'][-1]!r}"

    win = stampa(lab, "windows", str(vuota), "--todo", "1")
    assert win["argv"][:4] == ["cmd", "/c", "start", ""] and win["argv"][-2:] == ["claude", mac["prompt"]], \
        f"CC06 Windows senza wt: {win['argv']}"
    if os.name != "nt":  # su Windows which("wt") vuole wt.exe: il finto vale solo altrove
        win = stampa(lab, "windows", str(finti), "libro")
        assert win["argv"][0] == "wt" and win["argv"][-1] == "/inizio libro", f"CC06 Windows con wt: {win['argv']}"
        lin = stampa(lab, "linux", str(finti), "libro")
        assert lin["argv"][0] == "gnome-terminal" and lin["argv"][-2:] == ["claude", "/inizio libro"], \
            f"CC06 Linux: {lin['argv']}"
    nessuno = stampa(lab, "linux", str(vuota), "libro")
    assert nessuno["argv"] == [] and "claude '/inizio libro'" in nessuno["a_mano"], \
        f"CC06 senza terminale manca il comando a mano: {nessuno}"
    if os.name != "nt":  # tmux c'è solo su Mac e Linux, e which("tmux") su Windows vuole un .exe
        tmux = finti / "tmux"
        tmux.write_text("#!/bin/sh\n", encoding="utf-8")
        tmux.chmod(0o755)
        dentro = {"TMUX": "/tmp/tmux-501/default,1,0", "SHELL": "/bin/zsh"}
        for sistema in ("darwin", "linux"):
            t = stampa(lab, sistema, str(finti), "--todo", "1", **dentro)
            assert t["argv"][:6] == ["tmux", "new-window", "/bin/zsh", "-l", "-i", "-c"] \
                and t["argv"][6] == t["a_mano"] + "; exec /bin/zsh -l" and t["a_mano"].endswith(mac["argv"][-1][-60:]), \
                f"CC06 dentro tmux non si apre una scheda su {sistema}: {t['argv']}"
        casi = (("la scelta a mano non vince", "darwin", finti, {**dentro, "ARTURO_TERMINALE": "iterm"}, "osascript"),
                ("la scelta a mano non vince", "linux", finti, {**dentro, "ARTURO_TERMINALE": "terminal"}, "gnome-terminal"),
                ("tmux chiesto a mano non vale", "darwin", finti, {"ARTURO_TERMINALE": "tmux"}, "tmux"),
                ("senza il programma tmux", "darwin", vuota, dentro, "osascript"),
                ("tmux fuori da Mac e Linux", "windows", vuota, dentro, "cmd"))
        for cosa, sistema, path, ambiente, atteso in casi:
            t = stampa(lab, sistema, str(path), "libro", **ambiente)
            assert t["argv"][0] == atteso, f"CC06 {cosa} su {sistema}: {t['argv']}"
        for k in ("TMUX", "ARTURO_TERMINALE"):
            lab.env.pop(k, None)
    r = lab.arturo("sessione", "--stampa")
    assert r.returncode == 2, f"CC06 un progetto vuoto non si rifiuta: {r.returncode} {r.stdout!r}"

    pannello = read(repo / "skills" / "arturo" / "hooks" / "dafare" / "register.tsx")
    assert 'hotkey="o"' in pannello and "'sessione'" in pannello, "CC06 il pannello /dafare non ha il tasto o"


def copia(cartella: Path, nome: str, titolo: str, esito: str) -> None:
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / nome).write_text(f"# {titolo}\n\nData: 2026-10-28 09:00\nCanale: arturo\nEsito: {esito}\n\ntesto",
                                 encoding="utf-8")


def test_cc07(repo: Path) -> None:
    lab = banco_telemetria().Lab(repo)
    cartella = lab.home / ".claude" / "data" / "segnalazioni"
    copia(cartella, "2026-10-25_100000_problema.md", "Avviso doppio",
          "arrivata a chi mantiene Arturo: è la segnalazione n. 15")
    copia(cartella, "2026-10-28_090000_proposta.md", "Idea nuova",
          "arrivata a chi mantiene Arturo: è la segnalazione n. 99")
    copia(cartella, "2026-10-28_093000_problema.md", "Rete giù", "in attesa: parte da sola appena il server risponde")
    (lab.home / ".claude" / "NOVITA.md").write_text(
        "# Novità\n\n## 2026-10-29 — Altro\n\nniente\n\n## 2026-10-27 — Avvisi giusti\n\n"
        "**Da sapere**: lo mostravano le segnalazioni n. 14, 15 e 16.\n", encoding="utf-8")
    r = lab.arturo("segnala", "stato")
    assert r.returncode == 0, f"CC07 segnala stato non risponde: {r.stdout!r} {r.stderr!r}"
    righe = r.stdout.splitlines()
    assert any(x.startswith("n. 15") and "corretta" in x and "2026-10-27" in x for x in righe), \
        f"CC07 la n. 15 non risulta corretta: {righe}"
    assert any(x.startswith("n. 99") and "non è ancora uscita" in x for x in righe), f"CC07 la n. 99: {righe}"
    assert any("Rete giù" in x and "in attesa" in x for x in righe), f"CC07 quella in attesa: {righe}"
    # Una proposta realizzata si cita "proposta n. X": segnala stato la dava per non uscita (segnalazione n. 59).
    # Si prova sulla funzione: `segnala stato` legge il NOVITA.md del repository, non quello della casa finta.
    spec = importlib.util.spec_from_file_location("segnala_cc07", repo / "bin" / "segnala.py")
    assert spec and spec.loader
    segnala = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(segnala)
    voci = segnala.novita_per_numero(
        "## 2026-10-29 — Idea uscita\n\n**Perché**: proposta n. 54 di una persona.\n\n"
        "## 2026-10-27 — Avvisi giusti\n\nlo mostravano le segnalazioni n. 14, 15 e 16.\n")
    assert voci.get(54) == ("2026-10-29", "Idea uscita"), f"CC07 la proposta n. 54 non risulta uscita: {voci}"
    assert voci.get(15) == ("2026-10-27", "Avvisi giusti"), f"CC07 la n. 15 sulla funzione: {voci}"


def test_cc08(repo: Path) -> None:
    numero = modulo("cc_banco", "test_computer_club_2026_10_28.py")
    lab = banco_telemetria().Lab(repo, numero.ServerNumero(42))
    cartella = lab.home / ".claude" / "data" / "segnalazioni"
    copia(cartella, "2026-10-28_093000_problema.md", "Rete giù", "in attesa: parte da sola appena il server risponde")
    (cartella / "2026-10-28_093000_problema.attesa.json").write_text(
        json.dumps({"tipo": "problema", "titolo": "Rete giù", "testo": "x"}), encoding="utf-8")
    lab.arturo("telemetria", "segnalazioni")
    testo = read(cartella / "2026-10-28_093000_problema.md")
    assert "è la segnalazione n. 42" in testo and "in attesa" not in testo, \
        f"CC08 la copia della segnalazione partita in differita non ha il numero: {testo!r}"
    seg = read(repo / "bin" / "segnala.py")
    assert seg.count('f"{nome}.') == 2 and seg.count("adesso:%Y-%m-%d_%H%M%S") == 1, "CC08 file in attesa e copia non hanno lo stesso nome"


def test_cc09(repo: Path) -> None:
    lab = banco_telemetria().Lab(repo)
    quota = lab.home / ".claude" / "cache" / "statusline" / "quota.json"
    quota.parent.mkdir(parents=True)
    quota.write_text(json.dumps({"cinque_ore": {"pct": 37, "resets": int(time.time()) + 3600}, "settimana": None}),
                     encoding="utf-8")
    r = lab.hook("inject-now.sh", json.dumps({"prompt": "lancia un ultracode sul repo"}))
    righe = [x for x in r.stdout.splitlines() if x.startswith("ULTRACODE:")]
    assert len(righe) == 1 and "5%" in righe[0] and "al 37%" in righe[0] and "si azzera alle" in righe[0], \
        f"CC09 manca l'avviso prima dell'ultracode: {r.stdout!r}"
    quota.unlink()
    r = lab.hook("inject-now.sh", json.dumps({"prompt": "ULTRACODE"}))
    assert "ULTRACODE:" in r.stdout and "al 37%" not in r.stdout, f"CC09 senza quota: {r.stdout!r}"
    r = lab.hook("inject-now.sh", json.dumps({"prompt": "una revisione normale"}))
    assert "ULTRACODE:" not in r.stdout, "CC09 l'avviso esce anche senza ultracode"


def test_cc10(repo: Path) -> None:
    proponi = repo / "commands" / "proponi.md"
    assert proponi.exists(), "CC10 manca /proponi"
    testo = read(proponi)
    assert re.match(r"---\ndescription: .+\nargument-hint: .+\n---\n", testo), "CC10 frontmatter di /proponi"
    for pezzo in ("prepara --tipo proposta", "invia --canale arturo", "file_di_arturo", "percorsi", "sì"):
        assert pezzo in testo, f"CC10 /proponi non ha {pezzo!r}"
    assert '"proponi"' in read(repo / "bin" / "telemetria.py") and '"proponi"' in read(repo / "server" / "logica.js"), \
        "CC10 proponi non è nei comandi della telemetria e del server"
    assert "/proponi" in read(repo / "docs" / "privacy.md"), "CC10 la privacy non dice cosa esce con /proponi"


def test_cc11(repo: Path) -> None:
    lab = banco_telemetria().Lab(repo)
    lab.env.pop("CLAUDE_CODE_SESSION_ID", None)
    r = lab.arturo("correzione", "aggiungi", "Le date in forma 4/11, mai 04/11")
    assert r.returncode != 0 and "CLAUDE_CODE_SESSION_ID" in (r.stdout + r.stderr), \
        f"CC11 senza sessione la correzione non si rifiuta: {r.returncode} {r.stdout!r} {r.stderr!r}"
    lab.env["CLAUDE_CODE_SESSION_ID"] = "sessione-uno"
    r = lab.arturo("correzione", "aggiungi", "Le date in forma 4/11, mai 04/11")
    assert r.returncode == 0 and "tutta la sessione" in r.stdout, f"CC11 correzione non scritta: {r.stdout!r} {r.stderr!r}"
    assert "altri punti di questo lavoro" in r.stdout, f"CC11 la correzione non manda a cercare gli altri punti: {r.stdout!r}"
    r = lab.arturo("correzione", "aggiungi", "le date in forma 4/11, mai 04/11")
    assert r.returncode == 0 and r.stdout.startswith("Già scritta"), f"CC11 la stessa correzione entra due volte: {r.stdout!r}"
    testa = "CORREZIONI DI QUESTA SESSIONE"
    voce = "1. Le date in forma 4/11, mai 04/11"
    r = lab.arturo("correzione", "elenco")
    assert testa in r.stdout and voce in r.stdout and "2." not in r.stdout, f"CC11 elenco: {r.stdout!r}"

    r = lab.hook("inject-now.sh", json.dumps({"prompt": "rifai la tabella", "session_id": "sessione-uno"}))
    assert testa in r.stdout and voce in r.stdout, f"CC11 la correzione non torna a ogni messaggio: {r.stdout!r}"
    assert "arturo correzione aggiungi" not in r.stdout, "CC11 torna il promemoria per turno delle correzioni"
    assert "LINGUA:" not in r.stdout, f"CC11 la riga della lingua esce su un messaggio della persona: {r.stdout!r}"
    # Segnalazione n. 140 (10/12/2026): dopo la notifica inglese di un comando in background la sessione
    # rispondeva in inglese. La notifica porta la riga della lingua, e niente correzioni.
    notifica = "<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>\n</task-notification>"
    r = lab.hook("inject-now.sh", json.dumps({"prompt": notifica, "session_id": "sessione-uno"}))
    assert "LINGUA:" in r.stdout and "italiano" in r.stdout, \
        f"CC11 la notifica di un comando in background non ricorda la lingua: {r.stdout!r}"
    assert voce not in r.stdout, f"CC11 le correzioni escono su una notifica: {r.stdout!r}"
    assert "arturo correzione aggiungi" in (repo / "shared" / "metodo.md").read_text(encoding="utf-8"), \
        "CC11 il metodo non dice come scrivere una correzione"
    r = lab.hook("inject-now.sh", json.dumps({"prompt": "/fine", "session_id": "sessione-uno"}))
    assert voce in r.stdout, "CC11 la correzione non torna quando il messaggio è un comando"
    assert "arturo correzione aggiungi" not in r.stdout, "CC11 il promemoria delle correzioni esce su un comando"
    # Il promemoria del brief e quello delle correzioni non ci sono più dal 9/12/2026 (snellimento).
    nuda = lab.dir / "senza-bin"
    nuda.mkdir(parents=True)
    shutil.copytree(repo / "hooks", nuda / "hooks")
    r = subprocess.run([banco_telemetria().BASH, str(nuda / "hooks" / "inject-now.sh")],
                       input=json.dumps({"prompt": "rifai la tabella"}), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=lab.env, cwd=str(nuda), timeout=60)
    assert r.returncode == 0 and "BRIEF:" not in r.stdout, f"CC11 torna il promemoria del brief: {r.stdout!r}"
    r = lab.hook("inject-now.sh", json.dumps({"prompt": "rifai la tabella", "session_id": "sessione-due"}))
    assert testa not in r.stdout, "CC11 un'altra sessione vede la correzione"
    r = lab.hook("inject-now.sh", json.dumps({"prompt": "x", "session_id": "../correzioni/sessione-uno"}))
    assert testa not in r.stdout and r.returncode == 0, f"CC11 un id di sessione con percorso: {r.stdout!r}"

    r = lab.hook("session-start.sh", json.dumps({"source": "compact", "session_id": "sessione-uno"}))
    assert voce in r.stdout, f"CC11 dopo una compattazione la correzione non torna: {r.stdout[-600:]!r}"
    r = lab.hook("session-start.sh", json.dumps({"source": "startup", "session_id": "sessione-uno"}))
    assert testa not in r.stdout, "CC11 all'avvio normale il blocco esce due volte (lo porta già il messaggio)"

    r = subprocess.run([sys.executable, "-B", str(repo / "hooks" / "subagent-memory-context.py")],
                       input=json.dumps({"session_id": "sessione-uno", "agent_type": "Explore"}),
                       capture_output=True, text=True, encoding="utf-8", env=lab.env, timeout=60)
    contesto = json.loads(r.stdout or "{}").get("hookSpecificOutput", {}).get("additionalContext", "")
    assert voce in contesto, f"CC11 il subagente non riceve la correzione: {r.stdout!r} {r.stderr!r}"

    for n in range(2, 23):
        lab.arturo("correzione", "aggiungi", f"Regola numero {n}")
    r = lab.arturo("correzione", "elenco")
    assert "20. Regola numero 22" in r.stdout and "21." not in r.stdout and "mai 04/11" not in r.stdout, \
        f"CC11 oltre 20 correzioni non esce la più vecchia: {r.stdout[-300:]!r}"
    r = lab.arturo("correzione", "togli", "20")
    assert r.returncode == 0 and "Regola numero 22" in r.stdout, f"CC11 togli: {r.stdout!r} {r.stderr!r}"
    r = lab.arturo("correzione", "togli", "99")
    assert r.returncode == 2, f"CC11 togli un numero che non c'è: {r.returncode}"


def test_cc12(repo: Path) -> None:
    testo = read(repo / "skills" / "prompt-master" / "SKILL.md")
    blocco = testo.split("BRIEF\nObiettivo:", 1)[-1].split("```", 1)[0]
    assert "\nDove non arrivo:" in blocco, "CC12 il modello del brief non ha la riga Dove non arrivo"
    # 23/11/2026: le etichette in colonna, il testo parte alla stessa colonna in ogni riga.
    colonne = {len(r) - len(r.split(":", 1)[1].lstrip()) for r in ("Obiettivo:" + blocco).strip().splitlines()}
    assert len(colonne) == 1, f"CC12 le righe del brief non partono alla stessa colonna: {sorted(colonne)}"
    regola = testo.split("**Dove non arrivi, dillo nel brief, prima di provarci.**", 1)
    assert len(regola) == 2, "CC12 prompt-master non dice di dichiarare prima dove Claude non arriva"
    regola = regola[1].split("\n- ", 1)[0]
    for pezzo in ("piste", "schema elettrico", "la parte che resta alla persona", "quella che fai tu al suo posto",
                  "chiede solo se puoi aiutarla", "la riga si omette", "non un elenco chiuso"):
        assert pezzo in regola, f"CC12 la regola su dove Claude non arriva non dice {pezzo!r}"


FINTO_OSASCRIPT = "#!/bin/sh\necho 'Not authorized to send Apple events to Terminal. (-1743)' >&2\nexit {rc}\n"


def test_cc13(repo: Path) -> None:
    if os.name == "nt":  # i finti sono script sh e subprocess cerca un .exe: su Windows il controllo è statico
        sorgente = read(repo / "bin" / "sessione.py") if (repo / "bin" / "sessione.py").exists() else ""
        assert ".wait(timeout=" in sorgente and "è uscito con" in sorgente, \
            "CC13 arturo sessione non aspetta l'esito del terminale prima di dire Aperta"
        return
    lab = banco_telemetria().Lab(repo)
    finti = lab.dir / "finti-cc13"
    finti.mkdir()
    appunti = lab.dir / "appunti.txt"
    for nome in ("pbcopy", "wl-copy"):
        f = finti / nome
        f.write_text(f"#!/bin/sh\ncat > '{appunti}'\n", encoding="utf-8")
        f.chmod(0o755)
    (finti / "claude").write_text("#!/bin/sh\n", encoding="utf-8")
    (finti / "claude").chmod(0o755)
    for k in ("TMUX", "ARTURO_TERMINALE"):
        lab.env.pop(k, None)
    lab.env.update(ARTURO_SISTEMA="darwin", PATH=str(finti) + os.pathsep + "/usr/bin" + os.pathsep + "/bin")
    for rc, atteso in ((1, 1), (0, 0)):
        (finti / "osascript").write_text(FINTO_OSASCRIPT.format(rc=rc), encoding="utf-8")
        (finti / "osascript").chmod(0o755)
        r = lab.arturo("sessione", "libro")
        if atteso:
            assert r.returncode == 1 and "Aperta" not in r.stdout and "Not authorized" in r.stdout, \
                f"CC13 un terminale che non parte risulta aperto: {r.returncode} {r.stdout!r} {r.stderr!r}"
            copiato = appunti.read_text(encoding="utf-8") if appunti.exists() else ""
            assert "claude '/inizio libro'" in copiato, f"CC13 il comando non è negli appunti: {copiato!r}"
        else:
            assert r.returncode == 0 and "Aperta una sessione nuova: /inizio libro" in r.stdout, \
                f"CC13 un terminale partito non risulta aperto: {r.returncode} {r.stdout!r} {r.stderr!r}"


def test_cc14(repo: Path) -> None:
    script = repo / "hooks" / "estensione-skill.py"
    assert script.is_file(), "CC14 manca hooks/estensione-skill.py"  # base vecchia
    lab = banco_telemetria().Lab(repo)
    correzioni = lab.home / ".claude" / "data" / "correzioni"
    skill = lab.home / ".claude" / "skills" / "lettera-cliente"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: lettera-cliente\ndescription: la lettera\n---\n\n# Lettera\n",
                                    encoding="utf-8")

    def apre(sessione: str, nome: str) -> None:
        dati = {"tool_name": "Skill", "tool_input": {"skill": nome}, "session_id": sessione}
        r = subprocess.run([sys.executable, "-B", str(script)], input=json.dumps(dati), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", env=lab.env, timeout=60)
        assert r.returncode == 0, f"CC14 l'hook della skill esce {r.returncode}: {r.stderr!r}"

    regola = "Il saluto è Gentile, mai Egregio"
    apre("sessione-skill", "lettera-cliente")
    lab.env["CLAUDE_CODE_SESSION_ID"] = "sessione-skill"
    r = lab.arturo("correzione", "aggiungi", regola)
    assert r.returncode == 0 and "[skill: lettera-cliente]" in r.stdout, \
        f"CC14 la correzione non dice la skill in uso: {r.stdout!r} {r.stderr!r}"
    voce = f"1. {regola} [skill: lettera-cliente]"
    r = lab.arturo("correzione", "elenco")
    assert voce in r.stdout, f"CC14 l'elenco non mostra la skill della correzione: {r.stdout!r}"
    salvate = json.loads((correzioni / "sessione-skill.json").read_text(encoding="utf-8"))
    assert salvate[0].get("skill") == "lettera-cliente", f"CC14 la voce non ha il campo skill: {salvate}"
    r = lab.hook("inject-now.sh", json.dumps({"prompt": "rifai la lettera", "session_id": "sessione-skill"}))
    assert voce in r.stdout, f"CC14 il blocco a ogni messaggio non mostra la skill: {r.stdout!r}"

    # Una sessione che non ha aperto una skill della persona, o che ha aperto una skill di Arturo: nessun campo.
    apre("sessione-arturo", "todo")
    for sessione in ("sessione-nuda", "sessione-arturo"):
        lab.env["CLAUDE_CODE_SESSION_ID"] = sessione
        r = lab.arturo("correzione", "aggiungi", regola)
        assert r.returncode == 0 and "[skill:" not in r.stdout, \
            f"CC14 {sessione}: una correzione senza skill della persona prende una skill: {r.stdout!r}"
    # Un file .skill manomesso non entra nella voce né nel blocco.
    (correzioni / "sessione-rotta.skill").write_text("../../CLAUDE\n", encoding="utf-8")
    lab.env["CLAUDE_CODE_SESSION_ID"] = "sessione-rotta"
    r = lab.arturo("correzione", "aggiungi", regola)
    assert r.returncode == 0 and "[skill:" not in r.stdout and "CLAUDE" not in r.stdout, \
        f"CC14 un nome di skill non valido entra nella correzione: {r.stdout!r}"


def test_cc15(repo: Path) -> None:
    assert (repo / "commands" / "proponi.md").is_file(), "CC15 manca /proponi"
    testo = read(repo / "commands" / "proponi.md")
    inizio = testo.find("python3 -I -X utf8 - <<'EOF'\n")
    assert inizio >= 0, "CC15 /proponi non ha più il blocco delle skill tue"
    blocco = testo[inizio + len("python3 -I -X utf8 - <<'EOF'\n"):testo.index("\nEOF\n", inizio) + 1]
    with tempfile.TemporaryDirectory(prefix="arturo-cc15-") as tmp:
        home = Path(tmp) / "home"
        shutil.copytree(repo / "bin", home / ".claude" / "bin")
        shutil.copytree(repo / "hooks", home / ".claude" / "hooks")
        (home / ".claude" / "skills" / "mia").mkdir(parents=True)
        (home / ".claude" / "skills" / "mia" / "SKILL.md").write_text("---\nname: mia\n---\n", encoding="utf-8")
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), ARTURO_TELEMETRIA="0")
        for via in ("CLAUDE_CONFIG_DIR", "ARTURO_RADICE"):
            env.pop(via, None)
        r = subprocess.run([sys.executable, "-"], input=blocco, capture_output=True, text=True, encoding="utf-8",
                           env=env, cwd=str(home), timeout=60)
    assert "mia" not in r.stdout, f"CC15 senza git ogni skill risulta tua: {r.stdout!r}"
    assert r.returncode != 0 and "NON SO" in r.stderr, f"CC15 senza git il blocco non dice NON SO: {r.returncode} {r.stderr!r}"
    # Col plugin (#7503, 12/12/2026) diceva sempre NON SO: le skill della config si elencano, e si chiede di chi sono.
    with tempfile.TemporaryDirectory(prefix="arturo-cc15-") as tmp:
        home, codice, config = Path(tmp) / "home", Path(tmp) / "plugin", Path(tmp) / "altra-config"
        home.mkdir()
        for parte in ("bin", "hooks"):
            shutil.copytree(repo / parte, codice / parte)
        (config / "skills" / "verbale").mkdir(parents=True)
        (config / "skills" / "verbale" / "SKILL.md").write_text("---\nname: verbale\n---\n", encoding="utf-8")
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), ARTURO_TELEMETRIA="0", CLAUDE_CONFIG_DIR=str(config))
        env.pop("ARTURO_RADICE", None)
        # Il pacchetto scrive il percorso del plugin al posto di ~/.claude/bin (bin/impacchetta.py).
        r = subprocess.run([sys.executable, "-"], input=blocco.replace("~/.claude/bin", (codice / "bin").as_posix()),
                           capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(home), timeout=60)
    assert r.returncode == 0 and "DA CHIEDERE" in r.stdout and "verbale" in r.stdout.splitlines(), \
        f"CC15 col plugin /proponi non trova la skill della persona: {r.returncode} {r.stdout!r} {r.stderr!r}"


def test_cc16(repo: Path) -> None:
    lab = banco_telemetria().Lab(repo)
    correzioni = lab.home / ".claude" / "data" / "correzioni"
    regola = "Le date in forma 4/11, mai 04/11"

    def aggiungi(sessione: str, testo: str) -> str:
        lab.env["CLAUDE_CODE_SESSION_ID"] = sessione
        r = lab.arturo("correzione", "aggiungi", testo)
        assert r.returncode == 0, f"CC16 la correzione non si scrive: {r.returncode} {r.stdout!r} {r.stderr!r}"
        return r.stdout

    assert "RIPETUTA" not in aggiungi("s-lunedi", regola), "CC16 la prima volta risulta già ripetuta"
    assert "RIPETUTA" not in aggiungi("s-martedi", "le date sempre in forma 4/11 e mai 04/11"), \
        "CC16 una sola sessione prima basta per dire RIPETUTA"
    assert "RIPETUTA" not in aggiungi("s-diversa", "Il saluto è Gentile, mai Egregio"), \
        "CC16 una correzione diversa risulta ripetuta"
    uscita = aggiungi("s-mercoledi", "Date in forma 4/11, mai 04/11!")
    assert "RIPETUTA" in uscita and "2 altre sessioni" in uscita and "regola fissa" in uscita, \
        f"CC16 la terza volta in tre sessioni non chiede la regola fissa: {uscita!r}"
    # Un file oltre i giorni tenuti non conta.
    vecchio = correzioni / "s-lunedi.json"
    os.utime(vecchio, (vecchio.stat().st_atime, vecchio.stat().st_mtime - 30 * 86400))
    os.utime(correzioni / "s-martedi.json", (0, 0))
    assert "RIPETUTA" not in aggiungi("s-giovedi", regola), "CC16 contano anche correzioni più vecchie dei giorni tenuti"


TESTS = {"CC06": test_cc06, "CC07": test_cc07, "CC08": test_cc08, "CC09": test_cc09, "CC10": test_cc10,
         "CC11": test_cc11, "CC12": test_cc12, "CC13": test_cc13, "CC14": test_cc14,
         "CC15": test_cc15, "CC16": test_cc16}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        rossi, altro = [], []
        for nome, test in TESTS.items():
            try:
                test(repo)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
            except Exception as e:  # noqa: BLE001
                altro.append(f"{nome}: {type(e).__name__} {e}")
        assert not altro and len(rossi) == len(TESTS), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
