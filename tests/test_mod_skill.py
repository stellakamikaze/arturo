#!/usr/bin/env python3
"""Q01-Q14: mod e skill portati dalla config dell'autore il 15/10/2026.

Q01 il mod apri passa claude plugin validate e claude plugin test, e apre con il programma
predefinito del sistema (open, rundll32 url.dll, xdg-open), mai con un browser scelto nel codice. Su Windows
niente cmd, che espande %NOME% nel link (revisione del 4/12/2026).
Q02 l'aiuto per gws è l'hook hooks/gws-esito.py (dal 3/11/2026, prima il mod skills/gws): il mod non c'è
più, l'hook non nomina email vere e rimanda all'onboarding di docs/onboarding/ invece di ripeterlo. Il
comportamento lo prova MP01-MP03 (tests/test_mod_passo2_2026_11_03.py).
Q03 cache-fredda porta il segnale "token gws in errore" col suo test, niente banchi (3/11/2026), e non c'è
un cruscotto parallelo.
Q04 nei file nuovi non ci sono nomi, host, percorsi o email personali: dal 4/11/2026 anche nella skill humanizer
intera, nel disegno di come è fatto Arturo e negli altri file arrivati con humanizer e con la procedura guidata.
Q05 il catalogo dei tic della scrittura generata è la skill humanizer (da blader/humanizer, MIT, con la
sua LICENSE), collegata dalla skill ITS; il vecchio catalogo di ITS non c'è più (4/11/2026).
Q06 nomi e licenze allineati dopo humanizer (#4721, 4/11/2026): la sezione della voce nel CLAUDE.md ha il
nome che scrive /setup ("Come scrivo"), italiano-semplificato ha la LICENSE di AminBlg/SimpleEnglish, il
README cita le licenze delle tre skill adattate e la copia del disegno in NOVITA.md è uguale all'originale.
Q07 Impeccable è un rimando all'upstream: la nota in docs/ c'è e porta al kit visivo, la skill non è copiata.
Q08 prompt-master non dice più che il brief si mostra anche per una richiesta breve.
Q09 prompt-master e il promemoria di inject-now.sh caricano il corpo una volta per sessione e dopo
una compattazione, non a ogni richiesta (segnalazione n. 17, 27/10/2026).
Q10 Hallmark è un rimando all'upstream come Impeccable (30/10/2026): la nota in docs/ dice da dove
    installarla e come lavora con Impeccable, /setup fase 8c propone il kit visivo e lo installa solo dopo il
    sì (26/12/2026, #7883), senza npx; l'audit la conosce, la skill non è copiata.
Q11 shared/regole-interfaccia.md (6/11/2026): tre parti, chi vince, ogni regola col tipo e con una fonte
    che ha un URL, virgolette dritte, e chi fa design ci arriva da agente, metodo e docs (/setup porta a docs/hallmark.md: è al tetto di SR08).

Q12 le description di skill e comandi dicono cosa fanno e quando, senza la chiusa "Segui tutti i passi
    nell'ordine" e sotto i 1024 caratteri del limite delle Agent Skills (guide Anthropic, 19/11/2026).
Q14 /voce costruisce la voce della persona (27/11/2026, #6815): il comando c'è, il modello del file ha le
    quattro parti nell'ordine con la riga delle virgolette, /setup FASE 10 lo propone. Se la voce manca,
    voce-cresce.md chiede un testo solo e aspetta (26/12/2026, #7701): in 30 giorni nessuno aveva usato /voce.
Q16 shared/libreria-visiva.md (13/12/2026): ogni voce delle tabelle ha uno stato dell'elenco e una licenza, la scheda
    di svgdiagram dice cosa esce dal computer, e metodo, regole, docs e riferimento portano alla libreria.

Il banco richiede il binario `claude`. Sulla base cbd8305 ogni controllo deve fallire con un
AssertionError che comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List

# I nomi della config dell'autore: solo le impronte, in tests/igiene.py (#3505). I percorsi assoluti
# di una macchina non sono nomi e restano in chiaro.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import igiene  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leggi_testi import testo_setup  # noqa: E402

PERCORSO_MACCHINA = re.compile(r"/Users/")


def personali(testo: str) -> List[int]:
    """Le righe con un nome della config dell'autore o un percorso assoluto della sua macchina."""
    righe = [n for n, _ in igiene.trova(testo, igiene.AUTORE)]
    return sorted(set(righe + [n for n, linea in enumerate(testo.splitlines(), 1) if PERCORSO_MACCHINA.search(linea)]))


EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.)+[a-z]{2,}", re.IGNORECASE)
NUOVI = ("skills/arturo/hooks/apri", "hooks/gws-esito.py", "skills/arturo/hooks/cache-fredda", "skills/humanizer",
         "docs/impeccable.md", "docs/hallmark.md", "docs/come-e-fatto.md", "docs/diagram-design.md",
         "bin/humanizer-origine.py", "skills/italiano-semplificato/LICENSE", "shared/procedura-guidata.sh")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def claude() -> str:
    exe = shutil.which("claude")
    assert exe is not None, "Q01 claude mancante: il banco prova i mod con claude plugin validate e claude plugin test"
    return exe


def prova_mod(repo: Path, nome: str, codice: str) -> str:
    # Dal 3/11/2026 (mod passo 3) la parte sta in skills/arturo/hooks/<nome>: validate e test girano sul mod intero.
    cartella = repo / "skills" / "arturo"
    assert (cartella / ".claude-plugin" / "plugin.json").is_file(), f"{codice} manca il mod skills/arturo"
    assert list((cartella / "hooks" / nome).glob("register.ts*")), f"{codice} manca la parte skills/arturo/hooks/{nome}"
    # Claude Code scrive in UTF-8: letto con la codifica di Windows lo stdout diventa None.
    v = subprocess.run([claude(), "plugin", "validate", str(cartella)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    assert v.returncode == 0, f"{codice} validate di {nome}: rc={v.returncode} {v.stdout[-300:]}{v.stderr[-200:]}"
    t = subprocess.run([claude(), "plugin", "test", str(cartella)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=180)
    esito = t.stdout + t.stderr
    assert t.returncode == 0 and re.search(r"\b0 fail\b", esito), \
        f"{codice} plugin test di {nome}: rc={t.returncode}\n{rossi_del_test(esito)}"
    return esito


def rossi_del_test(esito: str) -> str:
    """Le righe "(fail)" del plugin test, ognuna col suo errore: la coda dell'uscita taglia il nome del test.

    4/11/2026 (#4748): un TB04 rosso nel gate sotto carico diceva solo "1 fail", e il test non si è più
    ripresentato in 11 giri, anche con il carico a 195. Senza il nome il rosso non si può indagare.
    """
    righe, blocchi, i = esito.splitlines(), [], 0
    while i < len(righe):
        if righe[i].startswith("(fail)"):
            fine = i + 1
            while fine < len(righe) and fine - i <= 12 and not righe[fine].startswith(("(pass)", "(fail)", "(skip)")):
                fine += 1
            blocchi.append("\n".join(r.rstrip() for r in righe[i:fine]).rstrip())
            i = fine
        else:
            i += 1
    if not blocchi:
        return esito[-600:]
    # Il gate mostra le ultime 40 righe del log: i primi due rossi stanno dentro anche col traceback sopra.
    return "\n".join("\n".join(blocchi[:2]).splitlines()[:24])


def sorgenti(cartella: Path) -> List[Path]:
    return [f for f in sorted(cartella.rglob("*")) if f.is_file() and ".claude-plugin/types" not in f.as_posix()
            and f.name != "tsconfig.json"]


def test_q01(repo: Path) -> None:
    esito = prova_mod(repo, "apri", "Q01")
    assert "programma predefinito" in esito and "(pass)" in esito, "Q01 mancano i test sul programma predefinito"
    codice = read(repo / "skills" / "arturo" / "hooks" / "apri" / "apri.ts")
    for parola in ("'open'", "'url.dll,FileProtocolHandler'", "'xdg-open'"):
        assert parola in codice, f"Q01 apri non usa {parola} per il suo sistema"
    assert "'cmd'" not in codice, "Q01 apri passa da cmd: un link con %NOME% porterebbe il valore della variabile al sito"
    assert not re.search(r"-a['\"]?\s*,|Chrome|Safari|Edge", codice) and "firefox" not in codice.lower(), \
        "Q01 apri sceglie un browser invece del programma predefinito"


def test_q02(repo: Path) -> None:
    assert not (repo / "skills" / "gws").exists(), "Q02 il mod skills/gws c'è ancora: l'aiuto per gws è un hook"
    hook = repo / "hooks" / "gws-esito.py"
    assert hook.is_file(), "Q02 manca hooks/gws-esito.py"
    codice = read(hook)
    trovati = [m.group(0) for m in EMAIL.finditer(codice) if not m.group(0).lower().endswith(("@example.org", "@example.com"))]
    assert not trovati, f"Q02 email vere nell'hook gws: {trovati[:3]}"
    assert "docs/onboarding/gws.md" in codice, "Q02 la nota non rimanda all'onboarding"
    assert "client_secret" not in codice and "-s drive" not in codice, "Q02 l'hook ripete l'onboarding"


def test_q03(repo: Path) -> None:
    assert not any("cruscotto" in p.name for p in (repo / "skills").iterdir()), "Q03 cruscotto parallelo"
    parte = repo / "skills" / "arturo" / "hooks" / "cache-fredda"
    assert (parte / "register.ts").is_file(), "Q03 manca la parte skills/arturo/hooks/cache-fredda"
    register = read(parte / "register.ts")
    # Dal 12/12/2026 il controllo dei token lo fa solo hooks/gws-token-health.py: il mod legge il suo esito.
    assert "gws-health.cache" in register and "$.process.run" not in register, "Q03 cache-fredda non legge l'esito di gws, o rilancia gws"
    # Dal 3/11/2026 i banchi rossi non stanno più sotto il prompt: li riceve chi mantiene Arturo.
    cache = read(repo / "skills" / "arturo" / "hooks" / "cache-fredda" / "cache.ts")
    assert "banchi-ultimo-esito.txt" not in register and "leggiBanchi" not in cache, \
        "Q03 cache-fredda mostra ancora i banchi rossi alla persona"
    esito = prova_mod(repo, "cache-fredda", "Q03")
    for nome in ("token gws in errore >", "solo eccezioni >"):
        assert nome in esito, f'Q03 manca il gruppo di test "{nome[:-2]}"'


def test_q04(repo: Path) -> None:
    mancanti = [n for n in NUOVI if not (repo / n).exists()]
    assert not mancanti, f"Q04 file nuovi assenti: {mancanti}"
    trovati = []
    for n in NUOVI:
        p = repo / n
        for f in (sorgenti(p) if p.is_dir() else [p]):
            linee = read(f).splitlines()
            for riga in personali(read(f)):
                if f.name == "plugin.json" and "Nejrotti" in linee[riga - 1]:
                    continue
                trovati.append(f"{f.relative_to(repo)}:{riga}")
            trovati += [f"{f.relative_to(repo)}: {m.group(0)}" for m in EMAIL.finditer(read(f))
                        if not m.group(0).lower().endswith(("@example.org", "@example.com"))]
    assert not trovati, "Q04 dati personali: " + "; ".join(trovati[:5])


def test_q05(repo: Path) -> None:
    # Dal 4/11/2026 il catalogo dei tic è la skill humanizer, adattata da github.com/blader/humanizer (MIT):
    # la licenza chiede la nota di copyright accanto al testo. Il vecchio catalogo di ITS è uscito, così i
    # cataloghi non sono due.
    skill = repo / "skills" / "humanizer" / "SKILL.md"
    assert skill.is_file(), "Q05 manca la skill humanizer"
    testo = read(skill)
    # La versione la nomina il controllo su ORIGINE più sotto: una versione fissa qui renderebbe rosso Q05
    # a ogni porting dell'origine (4.0.0, 15/11/2026).
    assert "github.com/blader/humanizer" in testo and "MIT" in testo, \
        "Q05 la skill humanizer non dice fonte e licenza"
    licenza = repo / "skills" / "humanizer" / "LICENSE"
    assert licenza.is_file() and "Siqi Chen" in read(licenza), "Q05 manca la nota MIT dell'originale"
    assert not (repo / "skills" / "italiano-semplificato" / "references" / "tic-scrittura-ia.md").exists(), \
        "Q05 il vecchio catalogo dei tic è ancora lì: i cataloghi sarebbero due"
    # Titoli tipici di tropes.fyi, che non dichiara una licenza: qui non devono comparire.
    for titolo in ("Avverbi magici", "La scappatoia", "Anafora abusata", "Tricolon"):
        assert titolo not in testo, f"Q05 titolo ripreso da una fonte senza licenza: {titolo}"
    assert "skills/humanizer/SKILL.md" in read(repo / "skills" / "italiano-semplificato" / "SKILL.md"), \
        "Q05 la skill ITS non rimanda a humanizer"
    # L'origine e la versione inglese (4/11/2026): ORIGINE fissa il commit, originale-en.md è l'originale a quel
    # commit, e SKILL.md nomina lo stesso commit. Dopo `bin/humanizer-origine.py porta` Q05 resta rosso finché
    # l'adattamento italiano non segue.
    voci = dict(r.split(" ", 1) for r in read(repo / "skills" / "humanizer" / "ORIGINE").splitlines() if " " in r)
    assert voci.get("repository", "").endswith("blader/humanizer") and voci.get("commit") and voci.get("versione"), \
        f"Q05 ORIGINE incompleta: {voci}"
    inglese = repo / "skills" / "humanizer" / "references" / "originale-en.md"
    assert inglese.is_file() and f'version: "{voci["versione"]}"' in read(inglese), \
        "Q05 l'originale inglese manca o non è alla versione di ORIGINE"
    # ORIGINE ha lo sha intero (finding 116); SKILL.md ne nomina i primi 7 caratteri.
    assert f"{voci['versione']} ({voci['commit'][:7]}" in testo, \
        f"Q05 l'adattamento italiano non nomina versione e commit di ORIGINE ({voci['versione']}, {voci['commit']})"
    assert "personale/humanizer.md" in testo and "Tre modi di scrivere" in testo, \
        "Q05 la skill non legge la voce dall'Orsa o non dice i tre modi di scrivere"
    # Dal porting della 5.0.0 (15/12/2026): ogni schema numerato dell'origine ha la sua voce nel catalogo
    # italiano, e l'indice di SKILL.md porta gli stessi numeri e titoli del catalogo.
    voce = re.compile(r"^### (\d+)\. (.+)$", re.M)
    catalogo = dict(voce.findall(read(skill.parent / "references" / "catalogo.md")))
    mancano = [f"{n}. {t}" for n, t in voce.findall(read(inglese)) if n not in catalogo]
    assert catalogo and not mancano, f"Q05 schemi dell'origine senza voce nel catalogo italiano: {mancano}"
    indice = dict(re.findall(r"^- §(\d+) (.+?)(?: \(debole da solo\)|: quando .*)?$", testo, re.M))
    assert indice == catalogo, f"Q05 indice e catalogo diversi: {sorted(set(indice.items()) ^ set(catalogo.items()))}"
    # L'origine lascia aggiungere un fatto che il modello sa vero: in Arturo no.
    assert "entrano solo se vengono dal testo o\n  dalla persona" in testo, \
        "Q05 la skill non dice più che un fatto entra solo dal testo o dalla persona"


def _disegno(testo: str) -> str:
    return testo.split("```diagramma\n", 1)[1].split("```", 1)[0] if "```diagramma\n" in testo else ""


def test_q06(repo: Path) -> None:
    schema = repo / "shared" / "setup-claude-md.md"
    assert schema.is_file(), "Q06 manca shared/setup-claude-md.md, lo schema del CLAUDE.md di /setup"
    sezione = re.search(r"\*\*(Come scriv\w)\*\*", read(schema))
    assert sezione, "Q06 lo schema del CLAUDE.md di /setup non ha la sezione della voce"
    nome, altro = sezione.group(1), "Come scrivi" if sezione.group(1) == "Come scrivo" else "Come scrivo"
    for rel in ("skills/humanizer/SKILL.md", "skills/humanizer/references/da-dove-viene.md", "README.md",
                "NOVITA.md", "docs/come-e-fatto.md"):
        testo = read(repo / rel) if (repo / rel).is_file() else ""
        assert f'"{altro}"' not in testo, f'Q06 {rel} cerca la sezione "{altro}", /setup scrive "{nome}"'
    assert f'"{nome}"' in read(repo / "skills" / "humanizer" / "SKILL.md"), f'Q06 humanizer non nomina "{nome}"'
    licenza = repo / "skills" / "italiano-semplificato" / "LICENSE"
    assert licenza.is_file() and "AminBlg" in read(licenza), "Q06 manca la nota MIT di AminBlg/SimpleEnglish"
    readme = read(repo / "README.md").split("## Licenza", 1)[-1]
    for rel in ("skills/humanizer/LICENSE", "skills/italiano-semplificato/LICENSE", "skills/prompt-master/LICENSE"):
        assert rel in readme, f"Q06 la sezione Licenza del README non cita {rel}"
    disegno = repo / "docs" / "come-e-fatto.md"
    originale = _disegno(read(disegno)) if disegno.is_file() else ""
    novita = read(repo / "NOVITA.md")
    copia = _disegno(novita[novita.find("docs/come-e-fatto.md"):])
    assert originale and copia == originale, "Q06 la copia del disegno in NOVITA.md non è uguale a docs/come-e-fatto.md"


def test_q07(repo: Path) -> None:
    nota = repo / "docs" / "impeccable.md"
    assert nota.is_file(), "Q07 manca docs/impeccable.md"
    testo = read(nota)
    assert "pbakaus/impeccable" in testo and "arturo kit installa visivo" in testo, "Q07 la nota non dice da dove installarla"
    assert not (repo / "skills" / "impeccable").exists(), "Q07 la skill impeccable è copiata in Arturo"


def _promemoria(repo: Path) -> Path:
    """Il promemoria sta in inject-now.py dal 23/11/2026 (#6492); prima in inject-now.sh."""
    py = repo / "hooks" / "inject-now.py"
    return py if py.is_file() else repo / "hooks" / "inject-now.sh"


def test_q08(repo: Path) -> None:
    # Piano di snellimento, 9/12/2026: il brief passa da obbligo a giudizio (supera il 15/10/2026).
    testo = read(repo / "skills" / "prompt-master" / "SKILL.md")
    importante = testo.split("## Importante", 1)[-1].split("## MODALITÀ PROMPT ESTERNO", 1)[0]
    assert "Il brief è un giudizio" in importante and "Il brief c'è sempre" not in importante, \
        "Q08 la sezione Importante chiede ancora il brief su ogni richiesta"
    assert "chiara e piccola parte senza brief" in testo, "Q08 prompt-master non lascia partire le richieste chiare e piccole"
    assert "PROMEMORIA = " not in read(_promemoria(repo)), "Q08 torna il promemoria del brief a ogni messaggio"


def test_q09(repo: Path) -> None:
    # Segnalazione n. 17 (27/10/2026): ogni Skill(prompt-master) rimette il corpo intero nel contesto,
    # anche se la copia di prima c'è ancora. Il brief resta su ogni richiesta, il corpo si carica una volta.
    testo = read(repo / "skills" / "prompt-master" / "SKILL.md")
    importante = testo.split("## Importante", 1)[-1].split("## MODALITÀ PROMPT ESTERNO", 1)[0]
    assert "una volta per sessione" in importante and "compattazione" in importante, \
        "Q09 la skill non dice che il corpo si carica una volta"
    assert "a ogni richiesta di lavoro: il corpo si legge" not in importante, "Q09 la skill chiede ancora di ricaricarsi a ogni richiesta"


def test_q10(repo: Path) -> None:
    # Federico, 30/10/2026: hallmark e impeccable lavorano in catena, come nella config dell'autore.
    nota = repo / "docs" / "hallmark.md"
    assert nota.is_file(), "Q10 manca docs/hallmark.md"
    testo = read(nota)
    assert "nutlope/hallmark" in testo and "arturo kit installa visivo" in testo, \
        "Q10 la nota non dice da dove installarla"
    assert "impeccable document" in testo and "lock the system" in testo, "Q10 la nota non dice chi scrive DESIGN.md"
    assert "install-hook.mjs" in testo, "Q10 la nota non avvisa dell'hook che scrive in settings.json"
    assert "docs/hallmark.md" in read(repo / "docs" / "impeccable.md"), "Q10 la nota di Impeccable non rimanda a Hallmark"
    setup = testo_setup(repo)
    fase = setup.split("## FASE 8c", 1)[-1].split("## FASE 9", 1)[0]
    assert "## La regola per il tuo CLAUDE.md" in testo and "impeccable guida, hallmark costruisce" in testo, \
        "Q10 la nota non porta la regola della catena per CLAUDE.md"
    assert "arturo kit mostra visivo" in fase and "npx" not in fase, "Q10 /setup fase 8c non propone il kit visivo"
    assert re.search(r"[Ss]olo dopo il sì: `[^`]*arturo kit installa visivo`", fase), "Q10 /setup installa il kit senza chiedere"
    assert "cosa esce dal computer" in fase, "Q10 /setup non dice cosa esce dal computer prima del sì"
    assert re.search(r'UPSTREAM = \{[^}]*"hallmark"', read(repo / "skills" / "system-audit" / "audit.sh")), \
        "Q10 l'audit non conosce hallmark come skill dell'upstream"
    assert not (repo / "skills" / "hallmark").exists(), "Q10 la skill hallmark è copiata in Arturo"


def test_q11(repo: Path) -> None:
    # Federico, 6/11/2026: i processi di design di Arturo seguono regole in più, senza doppioni con le due skill.
    nota = repo / "shared" / "regole-interfaccia.md"
    assert nota.is_file(), "Q11 manca shared/regole-interfaccia.md"
    testo = read(nota)
    for parte in ("## Parte A", "## Parte B", "## Parte C", "## Lasciate fuori", "## Fonti"):
        assert parte in testo, f"Q11 manca la sezione {parte}"
    assert "poi Impeccable e Hallmark, poi questo file" in testo, "Q11 il file non dice chi vince"
    voci = [r for r in testo.split("## Lasciate fuori")[0].splitlines() if r.startswith("- ")]
    assert len(voci) >= 60, f"Q11 le regole sono {len(voci)}"
    sigle = dict(re.findall(r"^- ([\w-]+): .*?(https://\S+)", testo.split("## Fonti")[1], re.M))
    for voce in voci:
        assert re.match(r"- \((fissa|default)\) ", voce), f"Q11 regola senza tipo: {voce[:60]}"
        fonti = re.search(r"\[([^\]]+)\]$", voce)
        assert fonti, f"Q11 regola senza fonte: {voce[:60]}"
        for sigla in fonti.group(1).split(", "):
            assert sigla.split()[0] in sigle or re.fullmatch(r"\d\.\d+\.\d+", sigla), f"Q11 fonte senza URL: {sigla}"
    assert not re.search("[\u201c\u201d\u00ab\u00bb]", testo), "Q11 virgolette non dritte"
    for lettore in ("agents/ui-ux-consultant.md", "shared/metodo-casi.md", "docs/impeccable.md", "docs/hallmark.md",
                    "docs/riferimento.md" if (repo / "docs" / "riferimento.md").is_file() else "README.md"):
        assert "regole-interfaccia.md" in read(repo / lettore), f"Q11 {lettore} non porta alle regole"


def test_q12(repo: Path) -> None:
    # Guida delle Agent Skills e best-practices di Claude Code (19/11/2026): la description dice cosa fa la skill
    # e quando usarla; i passi obbligati stanno nel corpo. Il limite delle Agent Skills è 1024 caratteri.
    file = sorted(repo.glob("skills/*/SKILL.md")) + sorted(repo.glob("commands/*.md"))
    assert file, "Q12 nessuna skill e nessun comando"
    for f in file:
        testo = read(f)
        if not testo.startswith("---"):
            continue
        testa = testo[3:testo.index("\n---", 3)]
        porta = " ".join(re.sub(r"(?m)^(description|when_to_use): >-$", "", testa).split())
        assert "Segui tutti i passi" not in porta, f"Q12 {f.relative_to(repo)} chiude la description con l'ordine dei passi"
        parti = re.findall(r"(?ms)^(?:description|when_to_use):(.*?)(?=^[a-z_-]+:|\Z)", testa)
        lunghezza = sum(len(" ".join(x.replace(">-", "").split())) for x in parti)
        assert lunghezza <= 1024, f"Q12 {f.relative_to(repo)}: description e when_to_use fanno {lunghezza} caratteri"
        # Snellimento, fase 6 (9/12/2026): la description entra nell'elenco delle skill a ogni sessione, sotto i
        # 300 caratteri. Anche per anatomy e diagram-design: la loro la mette bin/skill-origine.py.
        if parti:
            sola = " ".join(parti[0].replace(">-", "").split()).strip('"')
            assert len(sola) <= 300, f"Q12 {f.relative_to(repo)}: la description fa {len(sola)} caratteri, il tetto è 300"


FINITO_QUANDO = ("commands/aggiorna.md", "commands/diagnosi.md", "commands/guidami.md", "commands/proponi.md",
                 "commands/segnala.md", "skills/dichiarazione/SKILL.md", "skills/monitor/SKILL.md", "skills/revisione/SKILL.md", "skills/todo/SKILL.md")


def test_q13(repo: Path) -> None:
    # 21/11/2026: Arturo chiede "Finito quando" alle skill della persona (/creaskill), quindi lo dà alle sue che
    # producono un risultato che si può sbagliare. Ogni riga è una domanda da sì o no.
    for nome in FINITO_QUANDO:
        assert (repo / nome).is_file(), f"Q13 manca {nome}"
        testo = read(repo / nome)
        assert "\n## Finito quando\n" in testo, f"Q13 {nome} non ha la sezione Finito quando"
        sezione = testo.split("\n## Finito quando\n", 1)[1].split("\n## ", 1)[0]
        righe = [r for r in sezione.splitlines() if r.startswith("- ")]
        assert len(righe) >= 3, f"Q13 {nome}: Finito quando ha {len(righe)} righe, ne servono almeno 3"
        for r in righe:
            assert r.endswith("?"), f"Q13 {nome}: una riga di Finito quando non è una domanda: {r[:60]}"
    crea = read(repo / "commands" / "creaskill.md")
    assert "ha le quattro sezioni" in crea, "Q13 /creaskill non rilegge le quattro sezioni della skill scritta"
    assert "### [Priority] Issue Title" in read(repo / "agents" / "ui-ux-consultant.md"), \
        "Q13 l'agente ui-ux-consultant non ha un modello d'uscita"


PARTI_VOCE = ("## I miei testi", "## Le mie regole", "## Per tipo di testo", "## Le mie correzioni")


def test_q14(repo: Path) -> None:
    comando = repo / "commands" / "voce.md"
    assert comando.is_file(), "Q14 manca commands/voce.md, il comando /voce"
    voce = read(comando)
    assert "references/voce-modello.md" in voce and "solo dopo il suo sì" in voce, \
        "Q14 /voce non usa il modello o scrive il file senza il sì della persona"
    modello = repo / "skills" / "humanizer" / "references" / "voce-modello.md"
    assert modello.is_file(), "Q14 manca il modello del file della voce"
    testo = read(modello)
    posti = [testo.find(f"\n{parte}\n") for parte in PARTI_VOCE]
    assert -1 not in posti and posti == sorted(posti), f"Q14 il modello non ha le quattro parti in ordine: {posti}"
    assert "- Virgolette: dritte." in testo, "Q14 il modello non ha la riga delle virgolette"
    cresce = read(repo / "skills" / "humanizer" / "references" / "voce-cresce.md")
    assert "fai una domanda sola e chiudi il turno" in " ".join(cresce.split()) and "breve intervista" not in cresce, \
        "Q14 voce-cresce.md non chiede un testo solo prima di scrivere, o fa l'intervista a metà lavoro"
    assert "references/voce-modello.md" in read(repo / "skills" / "humanizer" / "SKILL.md"), \
        "Q14 humanizer non nomina il modello della voce"
    assert "col sì lancia `/voce`" in testo_setup(repo), "Q14 /setup non propone /voce alla fine del secondo tempo"


AGENTI_SENZA_CLAUDE_MD = ("test-runner", "performance-profiler", "ui-ux-consultant", "architecture-reviewer")


def test_q15(repo: Path) -> None:
    # Revisione del 10/11/2026: AG-1 quattro agent pagavano il CLAUDE.md intero a ogni lancio; AG-2 lo stack di una
    # persona (Vue, SCSS, Pinia) arrivava come premessa a tutti; AG-3 test-runner vedeva solo JavaScript.
    for nome in AGENTI_SENZA_CLAUDE_MD:
        testo = read(repo / "agents" / f"{nome}.md")
        testa = testo.split("\n---\n", 1)[0]
        assert re.search(r"(?m)^omitClaudeMd: true$", testa), f"Q15 {nome} non ha omitClaudeMd nel frontmatter"
    for nome in ("ui-ux-consultant", "performance-profiler"):
        assert not re.search(r"Vue|SCSS|Pinia", read(repo / "agents" / f"{nome}.md")), f"Q15 {nome} presuppone ancora Vue"
    runner = read(repo / "agents" / "test-runner.md")
    assert "validation-gate-lang.sh" in runner and "2 non è un PASS" in runner, \
        "Q15 test-runner non parte dal gate di Arturo o prende l'inconclusivo per verde"
    assert (repo / "bin" / "validation-gate-lang.sh").is_file(), "Q15 test-runner nomina un gate che non c'è"
    # 11/12/2026 (#5620, roadmap D): lancia e riporta, quindi basta il modello leggero. Gli agenti che giudicano
    # restano sul modello della sessione. Col plugin il gate non sta in ~/.claude/bin.
    assert re.search(r"(?m)^model: haiku$", runner.split("\n---\n", 1)[0]), "Q15 test-runner non è sul modello leggero"
    assert "~/.claude/bin/" not in runner, "Q15 test-runner cerca il gate solo nel clone"
    for nome in ("bug-finder", "architecture-reviewer", "structural-completeness-reviewer"):
        assert not re.search(r"(?m)^model:", read(repo / "agents" / f"{nome}.md").split("\n---\n", 1)[0]), \
            f"Q15 {nome} giudica, e non sta sul modello della sessione"


def test_q16(repo: Path) -> None:
    # 13/12/2026: un elenco solo per gli attrezzi visivi. Una voce senza stato o licenza non dice se si può usare.
    nota = repo / "shared" / "libreria-visiva.md"
    assert nota.is_file(), "Q16 manca shared/libreria-visiva.md"
    testo = read(nota)
    stati = set(re.findall(r"^- \*\*([^*]+)\*\*: ", testo.split("## Come si legge")[1].split("\n## ")[0], re.M))
    assert len(stati) == 5, f"Q16 gli stati sono {sorted(stati)}"
    strumenti = testo.split("## Strumenti e repository")[1].split("\n## ")[0]
    voci = [r for r in strumenti.splitlines() if r.startswith("| [") or r.startswith("| `")]
    assert len(voci) >= 15, f"Q16 le voci sono {len(voci)}"
    for voce in voci:
        celle = [c.strip() for c in voce.strip("|").split("|")]
        assert len(celle) == 4 and all(celle), f"Q16 voce incompleta: {voce[:60]}"
        assert celle[2] in stati, f"Q16 stato fuori elenco: {voce[:60]}"
    scheda = testo.split("## Scheda: svgdiagram")[1].split("\n## ")[0]
    assert "Cosa esce dal computer" in scheda and "Licenza" in scheda, "Q16 la scheda di svgdiagram è incompleta"
    assert "~/.claude/personale/libreria-visiva.md" in testo, "Q16 la libreria non lascia posto alla parte della persona"
    assert not re.search("[\u201c\u201d\u00ab\u00bb]", testo), "Q16 virgolette non dritte"
    for lettore in ("shared/metodo-casi.md", "shared/regole-interfaccia.md", "docs/diagram-design.md", "docs/riferimento.md"):
        assert "libreria-visiva.md" in read(repo / lettore), f"Q16 {lettore} non porta alla libreria"


TESTS: Dict[str, Callable[[Path], None]] = {
    "Q01": test_q01, "Q02": test_q02, "Q03": test_q03, "Q04": test_q04,
    "Q05": test_q05, "Q06": test_q06, "Q07": test_q07, "Q08": test_q08, "Q09": test_q09,
    "Q10": test_q10, "Q11": test_q11, "Q12": test_q12, "Q13": test_q13, "Q14": test_q14, "Q15": test_q15,
    "Q16": test_q16,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--solo", nargs="+", choices=list(TESTS), help="solo questi controlli (per i veleni)")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.solo:
        for nome in args.solo:
            TESTS[nome](repo)
        print(f"PASS {','.join(args.solo)} controlli={len(args.solo)} (solo)")
        return 0
    if args.baseline_ref:
        rossi, altro = [], []
        for nome, test in TESTS.items():
            try:
                test(repo)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
        assert not altro and len(rossi) == len(TESTS), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
