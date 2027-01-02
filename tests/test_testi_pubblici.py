#!/usr/bin/env python3
"""TP01-TP20: i testi pubblici di Arturo dicono cosa c'è nel rilascio (revisione del 22/11/2026, A3, A9, A10, #6418).

TP01 ROADMAP.md: nessuno "Stato:" dice "su dev", "su un ramo di sviluppo" o "col prossimo rilascio". Lo stato
     si legge dal contenuto del rilascio firmato: il 22/11 storico, intervista e fascicolo risultavano "su un
     ramo di sviluppo" ed erano nel plugin dalla 0.2.16. Un "uscito nella 0.2.X" nomina una versione esistente
     nella testa di "Uscito di recente" o prima.
TP02 La frase d'ingresso del README e di /setup è quella del sito e di INIZIA.md (#6091): il link di GitHub,
     ramo landing-v2. La pagina /inizia/ è una copia e non è l'ancora di fiducia.
TP03 Volta non trapela: l'aiuto di `arturo spazi` non la nomina (bin/spazi.py dice che Volta non è uno spazio),
     il metodo non la nomina, e le voci di NOVITA su Volta dicono che è una prova di chi mantiene Arturo.
TP04 docs/come-e-fatto.md mostra il mod e lo Sportello (server/), con la riga in tabella e il rimando a
     privacy.md; la copia del disegno in testa a NOVITA è uguale (lo controlla anche Q06 di test_mod_skill.py).
TP05 la ripresa da sola: la voce della roadmap dice che per gli utenti di Arturo è da fare, finché la logica
     sta solo in Volta (A3, D3).
TP06 il README installa il plugin (D2, passo 5b): la sezione Installazione dà i due comandi del plugin e non ha più
     il clone in ~/.claude, il blocco B= né il remote da rinominare.
TP07 chi usa più computer ha i suoi passi: docs/migrazione.md ha la sezione "Con più computer" col pull e lo script
     d'installazione, e i due messaggi di bin/migra.py rimandano lì invece di "si fa a mano".
TP08 lo spegnimento della copia ha una data decisa in ROADMAP: la voce del passaggio la dice come decisa, e
     "Da decidere" non la porta più (#5270, data confermata il 13/12/2026).
TP17 (revisione del 4/12/2026, apertura pubblica) ogni comando `arturo <nome>` citato nel README esiste in
     bin/arturo. Dove ci sono i moduli di bin/, anche la seconda parola (`arturo telemetria spegni`) esiste nel codice.
TP18 il primo arrivo: il README ha "In breve" prima delle promesse, con un rimando a ognuna delle sezioni
     Per chi è, Installazione, Il primo comando, Come si toglie, Cosa esce dal tuo computer; le sezioni ci sono,
     l'indice le elenca, e "Come si toglie" avverte di non lasciare i permessi senza le guardie (rilievo n. 30).
TP19 la riga a mano del README prende lo script d'installazione da GitHub, come dice lo script (rilievo n. 46), e
     i requisiti non chiedono più jq, che le guardie non usano.
TP20 i file di un repository pubblico: .github/CONTRIBUTING.md, .github/CODE_OF_CONDUCT.md e docs/crediti.md ci
     sono, il README li indica, e docs/crediti.md nomina ogni file di licenza di terzi passato con --licenze
     (di default quelli sotto skills/ e bin/ del repository).

Revisione del 4/12/2026, gruppo installazione e testi:
TP09 (rilievo n. 46) la riga a mano di README e docs/migrazione.md prende installa.sh da GitHub, non dal sito;
TP10 (rilievo n. 44) docs/migrazione.md dice le uscite 1, 3 e 4 di migra e i casi del banco fino all'ultimo;
TP11 (rilievo n. 30) README e docs/migrazione.md dicono come togliere Arturo, con `arturo impostazioni togli`;
TP12 (Cosa togliere) jq non è più fra i requisiti, /setup non rimanda a setup-herdr.md, e il README non dà a
     inject-now.sh il lavoro di inject-now.py;
TP13 (Cosa togliere) SECURITY.md dice che la chiave è l'ancora in ~/.claude/arturo, non "la copia già
     installata", e non parla più della punta di main senza firma;
TP14 (rilievi n. 47 e 48) lavori-lunghi.md non cita `tasks.py`, e dice l'eccezione di coda e inventario di /fine;
TP15 (rilievo n. 49) la regola 2 che /setup propone per il CLAUDE.md è quella del metodo (brief a giudizio);
TP16 (rilievo n. 50) il metodo separa anatomy da diagram-design: anatomy mai per schemi, flussi, architetture
     o grafici. La description di anatomy resta quella dell'origine (bin/skill-origine.py non la riscrive).
TP23 (segnalazione n. 165) il metodo tiene chiuse chat, posta e catture dello schermo senza una richiesta.

Con --avvelena ogni controllo riceve una copia del repository rotta nel punto che sorveglia, e deve fallire
col suo codice e il motivo atteso (VELENI). Con --baseline-ref la controprova: sulla base ogni caso è rosso,
tranne quelli di SENZA_BASE.
Solo libreria standard, Python 3.8 o successivo. Nessun modello.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FRASE = "Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md"
RAMI = re.compile(r"su dev\b|ramo di sviluppo|prossimo rilascio", re.I)
BETA = "Volta è una prova di chi mantiene Arturo"
INSTALLA_GITHUB = "https://raw.githubusercontent.com/stellakamikaze/arturo/landing-v2/sito/installa.sh"
PRIMO_ARRIVO = ("Per chi è", "Installazione", "Il primo comando", "Come si toglie", "Cosa esce dal tuo computer")
PUBBLICI = (".github/CONTRIBUTING.md", ".github/CODE_OF_CONDUCT.md", "docs/crediti.md")
# I file di licenza di terzi che docs/crediti.md deve nominare. L'elenco è scritto qui perché le copie dei
# veleni e della controprova non portano skills/ e bin/web/: TP20 lo confronta col repository quando c'è.
LICENZE = ("skills/anatomy/LICENSE", "skills/diagram-design/LICENSE", "skills/diagram-design/THIRD_PARTY_LICENSES.md",
           "skills/humanizer/LICENSE", "skills/italiano-semplificato/LICENSE", "skills/prompt-master/LICENSE",
           "bin/web/font/OFL.txt")
INSTALLA_SITO = "arturo.stellakamikaze.org/installa.sh"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8").replace("\r\n", "\n") if p.is_file() else ""


def stati(roadmap: str) -> list:
    return [r for r in roadmap.splitlines() if r.startswith("Stato:")]


def test_tp01(repo: Path) -> None:
    roadmap = read(repo / "ROADMAP.md")
    righe = stati(roadmap)
    assert righe, "TP01 la roadmap non ha righe Stato"
    sui_rami = [r[:80] for r in righe if RAMI.search(r)]
    assert not sui_rami, f"TP01 uno Stato parla dei rami, non del rilascio: {sui_rami[0]}"
    uscite = roadmap.split("## Uscito di recente", 1)[-1]
    versioni = set(re.findall(r"versione (0\.\d+\.\d+)", uscite))
    citate = set(re.findall(r"uscit[oaie] nella (0\.\d+\.\d+)", "\n".join(righe)))
    ignote = sorted(citate - versioni - {v for v in citate if tuple(map(int, v.split("."))) <= (0, 2, 4)})
    assert not ignote, f"TP01 uno Stato cita una versione che Uscito di recente non elenca: {ignote}"


def test_tp02(repo: Path) -> None:
    readme = read(repo / "README.md")
    assert FRASE in readme, "TP02 il README non usa la frase di INIZIA.md (#6091)"
    assert "arturo.stellakamikaze.org/inizia/" not in readme, "TP02 il README incolla ancora la pagina /inizia/"
    setup = read(repo / "commands" / "setup.md")
    assert FRASE in setup, "TP02 /setup rimanda a un'altra frase d'ingresso"


def test_tp03(repo: Path) -> None:
    arturo = read(repo / "bin" / "arturo")
    riga = next((r for r in arturo.splitlines() if r.strip().startswith('"spazi":')), "")
    assert riga and "Volta" not in riga, "TP03 l'aiuto di arturo spazi nomina Volta come spazio"
    metodo = read(repo / "shared" / "metodo.md") + read(repo / "shared" / "metodo-casi.md")
    assert "Volta" not in metodo, "TP03 il metodo di ogni persona nomina Volta"
    novita = read(repo / "NOVITA.md")
    voci = re.split(r"\n(?=## \d{4}-\d{2}-\d{2})", novita)
    senza = [v.splitlines()[0][3:60] for v in voci
             if re.match(r"## \d{4}-\d{2}-\d{2} — In Volta|## 2026-11-17 — (La ripartenza di /inizio diventa|Claude apre)", v)
             and BETA not in v]
    assert not senza, f"TP03 una voce di NOVITA su Volta non dice che è una prova: {senza[0]}"


def disegno(testo: str) -> str:
    return testo.split("```diagramma\n", 1)[1].split("```", 1)[0] if "```diagramma\n" in testo else ""


def test_tp04(repo: Path) -> None:
    pagina = read(repo / "docs" / "come-e-fatto.md")
    figura = disegno(pagina)
    assert "Sportello di Arturo" in figura and "server/" in figura, "TP04 il disegno non mostra lo Sportello (server/)"
    assert "il mod" in figura and "redazione dei segreti" in figura, "TP04 il disegno non mostra il mod"
    tabella = pagina.split("## Chi aggiorna cosa", 1)[-1]
    riga = next((r for r in tabella.splitlines() if r.startswith("| Sportello di Arturo")), "")
    assert "privacy.md" in riga, "TP04 la tabella non ha la riga dello Sportello col rimando a privacy.md"
    novita = read(repo / "NOVITA.md")
    copia = disegno(novita[novita.find("docs/come-e-fatto.md"):])
    assert copia == figura, "TP04 la copia del disegno in testa a NOVITA non è uguale a docs/come-e-fatto.md"


def test_tp05(repo: Path) -> None:
    roadmap = read(repo / "ROADMAP.md")
    voce = roadmap.split("{#ripresa}", 1)[-1].split("\n### ", 1)[0]
    stato = next((r for r in voce.splitlines() if r.startswith("Stato:")), "")
    assert "da fare per chi usa Arturo" in stato, "TP05 la voce della ripresa non dice che per gli utenti è da fare"


def sezione(testo: str, titolo: str) -> str:
    """Il testo di una sezione markdown che comincia con `titolo`, fino al titolo dello stesso livello dopo."""
    m = re.search(r"^(#+) " + re.escape(titolo) + r".*?$(.*?)(?=^\1 |\Z)", testo, re.M | re.S)
    return m.group(2) if m else ""


def test_tp06(repo: Path) -> None:
    inst = sezione(read(repo / "README.md"), "Installazione")
    assert inst, "TP06 il README non ha la sezione Installazione"
    for riga in ("claude plugin marketplace add stellakamikaze/arturo#catalogo", "claude plugin install arturo@arturo"):
        assert riga in inst, f"TP06 il README non installa il plugin: manca {riga}"
    for vecchio in ("git clone", 'B="$HOME/.claude-backup-', "remote rename origin upstream", "riporta-tuoi.sh"):
        assert vecchio not in inst, f"TP06 il README installa ancora il clone: {vecchio}"


def test_tp07(repo: Path) -> None:
    piu = sezione(read(repo / "docs" / "migrazione.md"), "Con più computer")
    assert piu, "TP07 docs/migrazione.md non ha la sezione Con più computer"
    for riga in ("git -C ~/.claude pull --ff-only", f"curl -fsSL {INSTALLA_GITHUB} | bash",
                 "arturo migra --unica-macchina"):
        assert riga in piu, f"TP07 i passi per più computer non dicono {riga}"
    migra = read(repo / "bin" / "migra.py")
    assert "si fa a mano" not in migra, "TP07 bin/migra.py dice ancora che con più computer si fa a mano"
    assert migra.count("docs/migrazione.md, sezione Con più computer") == 2, \
        "TP07 i messaggi di bin/migra.py non rimandano ai passi per più computer"


def test_tp08(repo: Path) -> None:
    roadmap = read(repo / "ROADMAP.md")
    voce = sezione(roadmap, "Il passaggio al plugin per chi usa già Arturo")
    data = re.search(r"\b\d{1,2} (gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|"
                     r"novembre|dicembre) 20\d\d\b", voce)
    assert data and "spegnimento della copia" in voce, "TP08 la voce del passaggio non dà la data di spegnimento della copia"
    assert "Data decisa" in voce and "è una proposta" not in voce, "TP08 la voce del passaggio dà la data come proposta"
    decidere = sezione(roadmap, "Da decidere")
    assert data.group(0) not in decidere and "#5270" not in decidere, "TP08 Da decidere porta ancora la data già decisa"


def ancora(titolo: str) -> str:
    """L'ancora che GitHub dà a un titolo: minuscole, spazi in trattini, punteggiatura via."""
    return "#" + re.sub(r"[^\w\- ]", "", titolo.lower()).replace(" ", "-")


def test_tp17(repo: Path) -> None:
    readme = read(repo / "README.md")
    cli = read(repo / "bin" / "arturo")
    comandi = set(re.findall(r'^    "([a-z]+)": \(', cli, re.M))
    assert len(comandi) > 10, "TP17 non leggo l'elenco COMANDI di bin/arturo"
    citati = sorted(set(re.findall(r"`arturo ([a-z]+)(?: ([a-z][a-z-]+))?", readme)))
    assert len(citati) > 10, "TP17 non trovo comandi `arturo ...` nel README"
    ignoti = sorted({a for a, _ in citati if a not in comandi})
    assert not ignoti, f"TP17 il README cita comandi che bin/arturo non ha: {['arturo ' + a for a in ignoti]}"
    moduli = list((repo / "bin").glob("*.py"))
    if len(moduli) > 10:  # il repository intero: le copie dei veleni portano solo bin/arturo e bin/migra.py
        codice = cli + "".join(read(m) for m in moduli + list((repo / "bin").glob("*/*.py")))
        senza = sorted(f"arturo {a} {b}" for a, b in citati if b and not re.search(rf"""["']{re.escape(b)}["']""", codice))
        assert not senza, f"TP17 il README cita sottocomandi che il codice di bin/ non ha: {senza}"


def test_tp18(repo: Path) -> None:
    readme = read(repo / "README.md")
    breve = sezione(readme, "In breve")
    assert breve, "TP18 il README non ha la sezione In breve per chi arriva la prima volta"
    assert readme.index("## In breve") < readme.index("## Tre promesse"), "TP18 In breve non sta prima delle promesse"
    for titolo in PRIMO_ARRIVO:
        assert sezione(readme, titolo).strip(), f"TP18 il README non ha la sezione {titolo}"
        assert f"]({ancora(titolo)})" in breve, f"TP18 In breve non rimanda alla sezione {titolo}"
        assert f"- [{titolo}]({ancora(titolo)})" in sezione(readme, "Indice"), f"TP18 l'indice non elenca {titolo}"
    assert readme.index("## Installazione") < readme.index("## Il primo comando") < readme.index("## Come si toglie") \
        < readme.index("## Cosa esce dal tuo computer") < readme.index("## Riferimento tecnico"), \
        "TP18 le sezioni del primo arrivo non sono in ordine, prima del riferimento tecnico"
    for comando in ("`/setup`", "`/inizio`", "`/fine`"):
        assert comando in sezione(readme, "Il primo comando"), f"TP18 Il primo comando non dice {comando}"
    toglie = sezione(readme, "Come si toglie")
    assert "permessi senza le guardie" in toglie, \
        "TP18 Come si toglie non avverte che senza la prima riga restano i permessi senza le guardie (rilievo n. 30)"
    esce = sezione(readme, "Cosa esce dal tuo computer")
    for parola in ("Anthropic", "arturo telemetria spegni", "arturo segnalazioni manuali", "docs/privacy.md"):
        assert parola in esce, f"TP18 Cosa esce dal tuo computer non dice: {parola}"


def test_tp19(repo: Path) -> None:
    mano = sezione(read(repo / "README.md"), "A mano")
    assert f"curl -fsSL {INSTALLA_GITHUB} | bash" in mano, \
        "TP19 la riga a mano del README non prende lo script da GitHub (rilievo n. 46)"
    assert "arturo.stellakamikaze.org/installa.sh | bash" not in mano, \
        "TP19 la riga a mano del README prende ancora lo script dal sito (rilievo n. 46)"
    requisiti = sezione(read(repo / "README.md"), "Requisiti")
    assert requisiti and "**jq**" not in requisiti, "TP19 i requisiti del README chiedono ancora jq"


def test_tp20(repo: Path) -> None:
    readme = read(repo / "README.md")
    for rel in PUBBLICI:
        assert len(read(repo / rel)) > 400, f"TP20 manca {rel}"
        assert f"]({rel})" in readme, f"TP20 il README non indica {rel}"
    crediti = read(repo / "docs" / "crediti.md")
    mancano = [rel for rel in LICENZE if rel not in crediti]
    assert not mancano, f"TP20 docs/crediti.md non nomina questi file di licenza: {mancano}"
    if (repo / "skills").is_dir():  # il repository intero: ogni file di licenza sotto skills/ e bin/ sta in LICENZE
        trovati = sorted(f.relative_to(repo).as_posix() for cartella in ("skills", "bin")
                         for f in (repo / cartella).rglob("*")
                         if f.is_file() and re.fullmatch(r"(LICEN[SC]E|COPYING|NOTICE|OFL|THIRD_PARTY_LICENSES)(\.\w+)?", f.name))
        fuori = [f for f in trovati if f not in LICENZE]
        assert not fuori, f"TP20 file di licenza di terzi che docs/crediti.md e LICENZE non elencano: {fuori}"
    condotta = read(repo / ".github" / "CODE_OF_CONDUCT.md")
    assert "Come segnalare" in condotta, "TP20 il codice di condotta non dice come segnalare"
    contribuire = read(repo / ".github" / "CONTRIBUTING.md")
    for parola in ("/segnala", "SECURITY.md", "verifica-allineamento.sh --toccati", "`dev`"):
        assert parola in contribuire, f"TP20 CONTRIBUTING non dice: {parola}"


def test_tp09(repo: Path) -> None:
    for rel in ("README.md", "docs/migrazione.md"):
        testo = read(repo / rel)
        assert INSTALLA_SITO not in testo and f"curl -fsSL {INSTALLA_GITHUB} | bash" in testo, \
            f"TP09 {rel} dà installa.sh dal sito e non da GitHub"


def test_tp10(repo: Path) -> None:
    doc = read(repo / "docs" / "migrazione.md")
    assert "3 per una possibile" in doc and "4 se il computer non sa verificare la firma" in doc, \
        "TP10 docs/migrazione.md non dice le uscite 3 e 4 di migra"
    banco = read(repo / "tests" / "test_migra_2026_11_05.py")
    ultimo = max(re.findall(r'"(MG\d\d)"', banco) or ["MG00"])
    assert f"MG01-{ultimo}" in doc, f"TP10 docs/migrazione.md non arriva a {ultimo}, l'ultimo caso del banco"


def test_tp11(repo: Path) -> None:
    for rel in ("README.md", "docs/migrazione.md"):
        togli = sezione(read(repo / rel), "Togliere Arturo")
        assert "impostazioni togli" in togli and "claude plugin uninstall" in togli and "lascia" in togli, \
            f"TP11 {rel} non dice come togliere Arturo con arturo impostazioni togli e arturo lascia"
    assert '"togli"' in read(repo / "bin" / "impostazioni.py"), "TP11 bin/impostazioni.py non ha il comando togli"


def test_tp12(repo: Path) -> None:
    readme, setup = read(repo / "README.md"), read(repo / "commands" / "setup.md")
    assert "## Installazione" in readme and "## FASE 10" in setup, "TP12 mancano README.md o commands/setup.md"
    assert "| **jq** |" not in readme and "for t in git node jq" not in setup and "`jq` è consigliato" not in setup, \
        "TP12 jq è ancora fra i requisiti"
    assert "setup-herdr" not in setup and not (repo / "shared" / "setup-herdr.md").exists(), \
        "TP12 /setup rimanda ancora a shared/setup-herdr.md"
    for frase in ("lo fa `inject-now.sh`", "lo lancia `inject-now.sh`", "`inject-now.sh` lo ricorda"):
        assert frase not in readme, f"TP12 il README dà a inject-now.sh il lavoro di inject-now.py: {frase}"


def test_tp13(repo: Path) -> None:
    sicurezza = read(repo / "SECURITY.md")
    assert "letta dalla copia già installata" not in sicurezza and "~/.claude/arturo/rilasci.allowed_signers" in sicurezza, \
        "TP13 SECURITY.md non dice che la chiave è l'ancora in ~/.claude/arturo"
    assert "punta di `main`" not in sicurezza, "TP13 SECURITY.md parla ancora della punta di main senza firma"


def test_tp14(repo: Path) -> None:
    lunghi = read(repo / "shared" / "lavori-lunghi.md")
    assert "tasks.py" not in lunghi, "TP14 lavori-lunghi.md cita tasks.py, che Arturo non ha"
    assert "Eccezione: la coda e l'inventario di `/fine`" in lunghi, \
        "TP14 lavori-lunghi.md non dice l'eccezione di coda e inventario di /fine"


def test_tp15(repo: Path) -> None:
    regola = next((r for r in read(repo / "shared" / "setup-claude-md.md").splitlines() if r.startswith('2. "')), "")
    metodo = read(repo / "shared" / "metodo.md")
    # Dal 9/12/2026 il brief è a giudizio, e nessun hook lo ricorda.
    for frase in ("ambigua", "a più passi o tocca un freno", "parte subito."):
        assert frase in metodo and frase in regola, f"TP15 la regola 2 di /setup non dice come il metodo: {frase}"
    assert "inject-now" not in regola, "TP15 la regola 2 di /setup cita ancora il promemoria di inject-now"


def test_tp16(repo: Path) -> None:
    riga = next((r for r in read(repo / "shared" / "metodo-casi.md").splitlines() if "`anatomy`" in r), "")
    assert "mai per schemi, flussi, architetture o grafici" in riga, \
        "TP16 il metodo non separa anatomy da diagram-design"


def test_tp21(repo: Path) -> None:
    # 8/12/2026: gli avvisi di sistema di Claude Code in inglese ("The user hasn't heard from you in a
    # while...") facevano rispondere in inglese le righe brevi. Il metodo (plugin) e la regola 3 di /setup
    # (clone) tengono la lingua del campo language.
    metodo = read(repo / "shared" / "metodo.md")
    regola = next((r for r in read(repo / "shared" / "setup-claude-md.md").splitlines() if r.startswith("3. la forma delle risposte")), "")
    assert "gli avvisi di sistema di Claude Code non cambiano la lingua" in metodo, "TP21 il metodo non tiene la lingua dopo un avviso in inglese"
    assert "anche dopo un avviso di sistema in inglese" in regola, \
        "TP21 la regola 3 di /setup non tiene la lingua dopo un avviso in inglese"


def test_tp22(repo: Path) -> None:
    # 8/12/2026: il testo inglese dell'avviso di silenzio arriva dal server (tengu_hushed_lark_text); la
    # variabile lo sostituisce (provato con claude -p --settings su 2.1.339).
    # Sulla base della controprova settings.json non c'è: il caso deve andare rosso, non rompersi.
    grezzo = read(repo / "settings.json")
    env = json.loads(grezzo).get("env", {}) if grezzo.strip() else {}
    testo = env.get("CLAUDE_CODE_SILENT_TURN_REMINDER_TEXT", "")
    # 11/12/2026 (#7479): "in italiano" fisso portava all'italiano anche chi scrive in inglese.
    assert "nella lingua in cui ti scrive (di solito l'italiano)" in testo, \
        "TP22 settings.json non sostituisce l'avviso inglese di Claude Code, o impone una lingua"
    # 25/12/2026 (#6331): il metodo lo dice con parole misurate su Sonnet, che col testo di prima seguiva il campo language.
    for rel, frase in (("shared/metodo.md", "nella lingua dell'ultimo messaggio della persona"),
                       ("hooks/inject-now.py", "nella lingua in cui ti"), ("hooks/session-start.sh", "nella lingua in cui ti")):
        assert frase in read(repo / rel), f"TP22 l'avviso inglese: {rel} non segue la lingua della persona"
    assert "chiedi quale vuole per le risposte" in read(repo / "commands" / "setup.md"), \
        "TP22 l'avviso inglese: /setup non chiede la lingua a chi scrive in un'altra"


def test_tp23(repo: Path) -> None:
    # 25/12/2026, segnalazione n. 165: per un elenco di file da buttare Claude aveva aperto le catture di una chat
    # privata e ne aveva citato le parole. Provato con claude -p, tre giri per parte: senza la regola apre tutte le
    # immagini della cartella, con la regola nessuna, e le apre ancora quando la persona lo chiede.
    metodo = read(repo / "shared" / "metodo.md")
    for frase in ("Chat, posta e catture dello schermo della persona si aprono solo se te lo chiede",
                  "senza riportarlo in un testo", "Vale anche quando lavori mentre la persona non c'è"):
        assert frase in metodo, f"TP23 il metodo lascia aprire i contenuti privati, manca: {frase}"


CASI = (("TP01", test_tp01), ("TP02", test_tp02), ("TP03", test_tp03), ("TP04", test_tp04), ("TP05", test_tp05),
        ("TP06", test_tp06), ("TP07", test_tp07), ("TP08", test_tp08), ("TP09", test_tp09), ("TP10", test_tp10),
        ("TP11", test_tp11), ("TP12", test_tp12), ("TP13", test_tp13), ("TP14", test_tp14), ("TP15", test_tp15),
        ("TP16", test_tp16),
        ("TP17", test_tp17), ("TP18", test_tp18), ("TP19", test_tp19), ("TP20", test_tp20), ("TP21", test_tp21),
        ("TP22", test_tp22), ("TP23", test_tp23))

VELENI = (
    ("TP01", [("ROADMAP.md", "Stato: uscito nella 0.2.4.", "Stato: in corso, su dev.")], "parla dei rami"),
    ("TP02", [("README.md", "incolla questa frase: `" + FRASE, "incolla questa frase: `Installa Arturo: "
               "https://arturo.stellakamikaze.org/inizia/")], "/inizia/"),
    ("TP03", [("shared/metodo-casi.md", "`/fine` non le scrive l'handoff e la elimina",
               "Volta la elimina alla chiusura, `/fine` non le scrive l'handoff")], "metodo"),
    ("TP04", [("docs/come-e-fatto.md", "┌─ Sportello di Arturo", "┌─ Server di Arturo")], "Sportello"),
    ("TP05", [("ROADMAP.md", "Stato: da fare per chi usa Arturo.", "Stato: in corso.")], "ripresa"),
    ("TP06", [("README.md", "claude plugin install arturo@arturo", "git clone https://github.com/stellakamikaze/arturo.git")],
     "installa"),
    ("TP07", [("bin/migra.py", "docs/migrazione.md, sezione Con più computer", "si fa a mano")], "più computer"),
    ("TP08", [("ROADMAP.md", "- Quando far partire il passaggio", "- Se spegnere la copia il 31 gennaio 2027.\n"
               "- Quando far partire il passaggio")], "Da decidere"),
    ("TP09", [("README.md", INSTALLA_GITHUB, "https://" + INSTALLA_SITO)], "da GitHub"),
    ("TP10", [("docs/migrazione.md", "4 se il computer non sa verificare la firma", "o 3 per il catalogo")], "uscite"),
    ("TP11", [("README.md", "lancia `arturo impostazioni togli`", "togli i permessi a mano")], "togliere"),
    ("TP12", [("commands/setup.md", "for t in git node; do", "for t in git node jq; do")], "jq"),
    ("TP13", [("SECURITY.md", "~/.claude/arturo/rilasci.allowed_signers", "letta dalla copia già installata")], "ancora"),
    ("TP14", [("shared/lavori-lunghi.md", "(`arturo todo`)", "(`tasks.py wait` o `arturo todo`)")], "tasks.py"),
    ("TP15", [("shared/setup-claude-md.md", "Una richiesta chiara e piccola parte subito. Domande",
               "Domande")], "metodo"),
    ("TP16", [("shared/metodo-casi.md", ", mai per schemi, flussi, architetture o grafici", "")], "anatomy"),
    ("TP17", [("README.md", "`arturo telemetria spegni`", "`arturo telemetrie spegni`")], "bin/arturo non ha"),
    ("TP18", [("README.md", "resterebbero i permessi senza le guardie", "resterebbe tutto com'è")], "rilievo n. 30"),
    ("TP19", [("README.md", "curl -fsSL " + INSTALLA_GITHUB + " | bash",
               "curl -fsSL https://arturo.stellakamikaze.org/installa.sh | bash")], "rilievo n. 46"),
    ("TP20", [("docs/crediti.md", "`skills/anatomy/LICENSE`", "accanto alla skill")], "file di licenza"),
    ("TP21", [("shared/setup-claude-md.md", "anche dopo un avviso di sistema in inglese", "come sempre")],
     "avviso in inglese"),
    ("TP22", [("settings.json", "nella lingua in cui ti scrive (di solito l'italiano)", "in italiano")], "avviso inglese"),
    ("TP23", [("shared/metodo.md", "si aprono solo se te lo chiede", "si aprono quando serve")], "contenuti privati"),
)

# Casi che sulla base 40d4e4a sono verdi: lì il README citava solo comandi veri. TP17 lo prova il suo veleno.
# Era TP09 prima della rinumerazione del 5/12 (9d3afd5): il nome qui era rimasto quello vecchio.
SENZA_BASE = {"TP17"}
FILE = ("hooks/inject-now.py", "hooks/session-start.sh", "ROADMAP.md", "README.md", "NOVITA.md", "bin/arturo", "settings.json", "shared/metodo.md", "shared/metodo-casi.md", "commands/setup.md",
        "docs/come-e-fatto.md", "docs/migrazione.md", "bin/migra.py", "bin/impostazioni.py", "SECURITY.md",
        "shared/lavori-lunghi.md", "shared/setup-claude-md.md", "shared/setup-herdr.md", "tests/test_migra_2026_11_05.py") + PUBBLICI


def copia_di(repo: Path) -> Path:
    copia = Path(tempfile.mkdtemp(prefix="arturo-testi-pubblici."))
    for rel in FILE:
        (copia / rel).parent.mkdir(parents=True, exist_ok=True)
        if (repo / rel).is_file():
            shutil.copy2(repo / rel, copia / rel)
    return copia


def avvelena(repo: Path) -> int:
    assert len(VELENI) == len(CASI), f"veleni {len(VELENI)} per {len(CASI)} controlli"
    casi = dict(CASI)
    inerti = []
    for codice, modifiche, motivo in VELENI:
        copia = copia_di(repo)
        try:
            for rel, vecchio, nuovo in modifiche:
                testo = read(copia / rel)
                assert testo.count(vecchio) >= 1, f"veleno {codice}: il punto da rompere non c'è più in {rel}"
                (copia / rel).write_bytes(testo.replace(vecchio, nuovo, 1).encode("utf-8"))
            try:
                casi[codice](copia)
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


def base(repo: Path, ref: str) -> Path:
    copia = Path(tempfile.mkdtemp(prefix="arturo-testi-pubblici-base."))
    for rel in FILE:
        r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{rel}"], capture_output=True)
        if r.returncode == 0:
            (copia / rel).parent.mkdir(parents=True, exist_ok=True)
            (copia / rel).write_bytes(r.stdout)
    return copia


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.avvelena:
        return avvelena(repo)
    radice = base(repo, args.baseline_ref) if args.baseline_ref else repo
    errori = []
    try:
        for codice, caso in CASI:
            try:
                caso(radice)
            except AssertionError as e:
                errori.append(str(e))
    finally:
        if args.baseline_ref:
            shutil.rmtree(radice, ignore_errors=True)
    if args.baseline_ref:
        codici = sorted({e.split()[0] for e in errori} - SENZA_BASE)
        attesi = [c for c, _ in CASI if c not in SENZA_BASE]
        assert codici == attesi, f"baseline non discriminante: rossi {codici}, attesi {attesi}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for e in errori:
        print("KO", e)
    if errori:
        return 1
    print(f"PASS {','.join(c for c, _ in CASI)} controlli={len(CASI)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
