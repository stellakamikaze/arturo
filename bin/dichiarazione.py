#!/usr/bin/env python3
"""arturo dichiarazione: la dichiarazione d'uso dell'IA per una consegna, e il controllo dei file che escono (#7124).

  arturo dichiarazione prepara CARTELLA|FILE... [--da AAAA-MM-GG] [--committente NOME] [--revisione TESTO]
                               [--fuori TESTO] [--salva FILE] [--json]
                      la bozza della dichiarazione, e le domande da fare alla persona
  arturo dichiarazione registra CARTELLA [--da AAAA-MM-GG]
                      porta nel registro di provenienza le scritture che le sessioni ricordano ancora
  arturo dichiarazione controlla CARTELLA|FILE... [--json]
                      dati personali, tracce del metodo e marcature dell'IA nei file che escono
  arturo dichiarazione pulisci FILE
                      una copia FILE.pulito.EST senza i dati personali; l'originale resta com'è

Al cliente va il cosa: dove c'è IA, con quale strumento, chi ha controllato. Il come resta riservato: prompt,
script e metodo non entrano mai nella bozza.

Il registro sta in <config>/data/provenienza/registro.jsonl, uno per config, senza taglio: una riga per
scrittura, con ora, sessione, percorso, strumento, modello, committente, organizzazione e impronta del file. Nasce
dai transcript di Claude Code, che dopo `cleanupPeriodDays` spariscono: per questo `prepara` registra sempre,
prima di scrivere la bozza. Una scrittura dalla shell si riconosce dall'ora del file, che cade dentro un comando
della sessione: è una stima. Un file scritto da un'altra app resta fuori, e la bozza lo conta.

Arturo non toglie mai le marcature di provenienza dell'IA: Content Credentials (C2PA), digitalSourceType e
watermark. Un file che le ha non si pulisce, perché cambiarlo romperebbe la credenziale.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
import profilo as _profilo  # noqa: E402
from radici import _corto, radice_orsa  # noqa: E402
sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import scoperta  # noqa: E402

USO = __doc__.split("\n\n")[1]
SCRITTURA = ("Edit", "MultiEdit", "Write", "NotebookEdit")
MARGINE = 2.0  # secondi: il disco e il transcript non segnano la stessa ora
TETTO_FILE = 5000
TETTO_PESO = 200 * 1024 * 1024
SALTA = {"node_modules", "__pycache__", "venv"}
TIPI = {
    "immagini e video": "png jpg jpeg gif webp svg heic tif tiff bmp avif psd ai mp4 mov webm",
    "documenti": "pdf docx doc odt pptx ppt key xlsx xls ods pages numbers rtf epub indd",
    "codice": "py js mjs cjs ts tsx jsx sh rb go rs java c h cpp css scss vue astro html htm json yaml yml toml sql "
              "ps1 swift php lua ipynb svelte",
    "testi": "md txt csv tsv srt vtt rst tex",
}
DA_CHIEDERE = "[DA CHIEDERE]"


# --- I transcript e il registro -----------------------------------------------------------------------------

def _ora(testo) -> Optional[float]:
    try:
        return dt.datetime.fromisoformat(str(testo).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _chiave(p: str) -> str:
    """Il percorso da confrontare: assoluto, coi link risolti, senza il worktree."""
    return os.path.normcase(scoperta.normalizza(os.path.realpath(p)))


def _dentro(figlio: str, padre: str) -> bool:
    padre = padre.rstrip("/\\")
    return figlio == padre or figlio.startswith((padre + "/", padre + "\\"))


def _righe(f: Path, parola: str) -> Iterable[dict]:
    """Le righe del transcript che nominano la cartella: un transcript pesa anche decine di MB."""
    try:
        with open(f, encoding="utf-8", errors="replace") as h:
            for riga in h:
                if parola in riga and "tool_" in riga:
                    try:
                        d = json.loads(riga)
                    except ValueError:
                        continue
                    if isinstance(d, dict):
                        yield d
    except OSError:
        return


def dai_transcript(radice: Path, cartella: str, da: float) -> Tuple[List[dict], List[dict]]:
    """(scritture, comandi) delle sessioni che hanno lavorato in `cartella` dopo `da`."""
    scritture, comandi = [], []
    parola = json.dumps(os.path.basename(cartella.rstrip("/\\")), ensure_ascii=False)[1:-1]
    base = _chiave(cartella)
    for f in sorted((radice / "projects").glob("**/*.jsonl")):
        try:
            if f.stat().st_mtime < da:
                continue
        except OSError:
            continue
        attese: Dict[str, dict] = {}
        for d in _righe(f, parola):
            m = d.get("message")
            contenuto = m.get("content") if isinstance(m, dict) else None
            ora = _ora(d.get("timestamp"))
            if not isinstance(contenuto, list) or ora is None:
                continue
            for c in contenuto:
                if not isinstance(c, dict):
                    continue
                ti = c.get("input") if isinstance(c.get("input"), dict) else {}
                if c.get("type") == "tool_use":
                    e = {"ora": ora, "fine": ora, "sessione": str(d.get("sessionId") or f.stem),
                         "modello": str(m.get("model") or ""), "strumento": c.get("name"), "errore": False}
                    if c.get("name") in SCRITTURA:
                        p = ti.get("file_path") or ti.get("notebook_path")
                        if not isinstance(p, str) or not _dentro(_chiave(os.path.join(str(d.get("cwd") or ""), p)), base):
                            continue
                        e["percorso"] = _chiave(os.path.join(str(d.get("cwd") or ""), p))
                        scritture.append(e)
                    elif c.get("name") in ("Bash", "PowerShell") and _dentro(_chiave(str(d.get("cwd") or "/")), base):
                        comandi.append(e)
                    else:
                        continue
                    attese[str(c.get("id"))] = e
                elif c.get("type") == "tool_result" and str(c.get("tool_use_id")) in attese:
                    e = attese.pop(str(c["tool_use_id"]))
                    e["fine"] = ora
                    e["errore"] = bool(c.get("is_error"))
    # Un comando finito male può aver scritto lo stesso; un Edit rifiutato no.
    return [e for e in scritture if not e["errore"] and e["ora"] >= da], [e for e in comandi if e["ora"] >= da]


def _registro(radice: Path) -> Path:
    return radice / "data" / "provenienza" / "registro.jsonl"


def leggi_registro(radice: Path, cartella: str = "") -> List[dict]:
    fuori = []
    base = _chiave(cartella) if cartella else ""
    try:
        with open(_registro(radice), encoding="utf-8") as h:
            for riga in h:
                try:
                    d = json.loads(riga)
                except ValueError:
                    continue
                if isinstance(d, dict) and isinstance(d.get("percorso"), str) \
                        and (not base or _dentro(d["percorso"], base)):
                    fuori.append(d)
    except OSError:
        pass
    return fuori


def impronta(p: str) -> str:
    h = hashlib.sha256()
    try:
        with open(p, "rb") as f:
            for pezzo in iter(lambda: f.read(1 << 20), b""):
                h.update(pezzo)
    except OSError:
        return ""
    return h.hexdigest()


def registra(radice: Path, cartella: str, da: float, files: List[str]) -> int:
    """Aggiunge al registro le scritture nuove. Torna quante."""
    scritture, comandi = dai_transcript(radice, cartella, da)
    noti = {(d.get("sessione"), d.get("ora"), d["percorso"], d.get("strumento")) for d in leggi_registro(radice)}
    try:
        p = _profilo.leggi(radice) or {}
    except ValueError:
        p = {}
    org = _profilo.account(radice).get("uuid", "")
    ore = {}
    for f in files:
        try:
            ore[_chiave(f)] = os.stat(f).st_mtime
        except OSError:
            pass
    # Una scrittura dalla shell: l'ora del file cade dentro un comando, e nessun Edit la spiega.
    for k, ora_file in ore.items():
        if any(e["percorso"] == k and abs(e["fine"] - ora_file) <= MARGINE for e in scritture):
            continue
        for c in comandi:
            if c["ora"] - MARGINE <= ora_file <= c["fine"] + MARGINE:
                scritture.append({**c, "percorso": k})
                break
    nuove = []
    for e in scritture:
        ora = dt.datetime.fromtimestamp(e["ora"], dt.timezone.utc).isoformat(timespec="seconds")
        if (e["sessione"], ora, e["percorso"], e["strumento"]) in noti:
            continue
        noti.add((e["sessione"], ora, e["percorso"], e["strumento"]))
        # L'impronta vale solo se il file è ancora quello di questa scrittura.
        ferma = e["ora"] - MARGINE <= ore.get(e["percorso"], 0) <= e["fine"] + MARGINE
        nuove.append({"ora": ora, "sessione": e["sessione"], "percorso": e["percorso"], "strumento": e["strumento"],
                      "modello": e["modello"], "committente": p.get("committente", ""), "organizzazione": org,
                      "impronta": impronta(e["percorso"]) if ferma else ""})
    if nuove:
        f = _registro(radice)
        f.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with open(f, "a", encoding="utf-8", newline="\n", opener=lambda p, modo: os.open(p, modo, 0o600)) as h:
            for d in nuove:
                h.write(json.dumps(d, ensure_ascii=False) + "\n")
    return len(nuove)


# --- La consegna --------------------------------------------------------------------------------------------

def _git(cartella: str, *args: str) -> Optional[str]:
    try:
        r = subprocess.run(["git", "-C", cartella, "-c", "core.quotepath=off", *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def elenco(bersagli: List[str]) -> List[str]:
    """I file della consegna: quelli scritti, e quelli delle cartelle (in un repository senza gli ignorati)."""
    fuori = []
    for b in bersagli:
        if not os.path.isdir(b):
            fuori.append(b)
            continue
        visti = _git(b, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        if visti is not None:
            fuori += [os.path.join(b, x) for x in visti.split("\0") if x and os.path.isfile(os.path.join(b, x))]
            continue
        for cartella, sotto, nomi in os.walk(b):
            sotto[:] = sorted(s for s in sotto if not s.startswith(".") and s not in SALTA)
            fuori += [os.path.join(cartella, n) for n in sorted(nomi) if not n.startswith(".")]
            if len(fuori) > TETTO_FILE:
                break
    return list(dict.fromkeys(os.path.abspath(x) for x in fuori))[:TETTO_FILE]


def tipo(p: str) -> str:
    est = os.path.splitext(p)[1].lower().lstrip(".")
    return next((t for t, v in TIPI.items() if est in v.split()), "altri file")


def raccogli(bersagli: List[str], da: float) -> dict:
    radice = radice_orsa()
    files = elenco(bersagli)
    comune = bersagli[0] if os.path.isdir(bersagli[0]) else os.path.dirname(os.path.abspath(bersagli[0]))
    registra(radice, comune, da, files)
    limite = dt.datetime.fromtimestamp(da, dt.timezone.utc).isoformat()
    per: Dict[str, List[dict]] = {}
    for d in leggi_registro(radice):
        if str(d.get("ora")) >= limite:
            per.setdefault(d["percorso"], []).append(d)
    voci, usati = [], []
    for f in files:
        r = per.get(_chiave(f), [])
        usati += r
        if not r:
            stato = "fuori"
        elif any(x.get("impronta") and x["impronta"] == impronta(f) for x in r):
            stato = "registro"
        else:
            stato = "cambiato"
        voci.append({"file": os.path.relpath(f, comune).replace(os.sep, "/"), "tipo": tipo(f), "stato": stato})
    ore = sorted(str(d["ora"])[:10] for d in usati)
    commit = _git(comune, "log", f"--since={int(da)}", "--format=%x1e%B") if os.path.isdir(comune) else None
    messaggi = [m for m in (commit or "").split("\x1e") if m.strip()]
    try:
        p = _profilo.leggi(radice) or {}
    except ValueError:
        p = {}
    return {"consegna": os.path.basename(os.path.abspath(bersagli[0]).rstrip("/\\")),
            "committente": p.get("committente", ""), "organizzazione": _profilo.account(radice).get("nome", ""),
            "dal": ore[0] if ore else "", "al": ore[-1] if ore else "",
            "modelli": sorted({str(d.get("modello")) for d in usati if str(d.get("modello") or "").startswith("claude")}),
            "file": voci, "commit": len(messaggi),
            "commit_ia": sum(1 for m in messaggi if re.search(r"(?im)^(co-authored-by:.*claude|claude-session:)", m))}


def bozza(d: dict, revisione: str, fuori: str) -> str:
    righe = ["# Dichiarazione d'uso dell'IA", "", f"- Consegna: {d['consegna']}",
             f"- Committente: {d['committente'] or DA_CHIEDERE}",
             f"- Periodo: {'dal ' + d['dal'] + ' al ' + d['al'] if d['dal'] else DA_CHIEDERE}"]
    modelli = f", modelli {', '.join(d['modelli'])}" if d["modelli"] else ""
    ia = [v for v in d["file"] if v["stato"] != "fuori"]
    righe.append(f"- Strumento: Claude Code di Anthropic{modelli}" if ia else "- Strumento: nessuna traccia di Claude Code")
    righe += ["", "## Dove c'è IA", ""]
    if ia:
        righe += ["| Tipo | File | Scritti o modificati con l'IA |", "|---|---|---|"]
        tutti, con = Counter(v["tipo"] for v in d["file"]), Counter(v["tipo"] for v in ia)
        righe += [f"| {t} | {tutti[t]} | {con[t]} |" for t in list(TIPI) + ["altri file"] if tutti[t]]
    else:
        righe.append("Il registro non ha scritture dell'IA su questi file.")
    righe += ["", "## Chi ha controllato", "", revisione or f"{DA_CHIEDERE} chi ha rivisto, e che cosa.",
              "", "## Lavoro fuori da Claude Code", "",
              fuori or f"{DA_CHIEDERE} altri strumenti di IA, immagini generate, parti fatte a mano.",
              "", "## Copertura", ""]
    n = Counter(v["stato"] for v in d["file"])
    righe.append(f"{len(d['file'])} file: {n['registro']} nel registro come sono ora, {n['cambiato']} nel registro e poi "
                 f"cambiati o non confermati, {n['fuori']} fuori registro.")
    righe += ["", "Fuori registro vuol dire che nessuna sessione di Claude Code ricordata li ha scritti. Le scritture "
              "dalla shell si riconoscono dall'ora del file, e sono una stima.",
              "", "## Marcature", "", "Le marcature di provenienza dell'IA presenti nei file non si tolgono."]
    return "\n".join(righe) + "\n"


# --- Il controllo dei file che escono -----------------------------------------------------------------------

_CASA = re.compile(rb"(?:/(?:Users|home)/|[A-Za-z]:[\\/]{1,2}Users[\\/]{1,2})([A-Za-z0-9._-]{2,40})")
_METODO = re.compile(rb"(?:\.claude[\\/]|\bCLAUDE\.md\b|\bSKILL\.md\b)")
_CAMPI_OFFICE = (("docProps/core.xml", "dc:creator", "autore"), ("docProps/core.xml", "cp:lastModifiedBy", "ultima modifica di"),
                 ("docProps/app.xml", "Manager", "responsabile"))
OFFICE = (".docx", ".xlsx", ".pptx")
TESTI = tuple("." + e for e in (TIPI["codice"] + " " + TIPI["testi"]).split()) + (".svg",)


def marcature(b: bytes) -> List[str]:
    fuori = []
    if b"c2pa" in b and (b"jumb" in b or b"caBX" in b):
        fuori.append("Content Credentials (C2PA)")
    if b"trainedAlgorithmicMedia" in b or b"TrainedAlgorithmicMedia" in b:
        fuori.append("digitalSourceType dell'IA")
    return fuori


def _campo(xml: str, nome: str) -> Optional["re.Match"]:
    return re.search(rf"(<{nome}(?:\s[^>]*)?>)([^<]*)(</{nome}>)", xml)


def _pezzi_png(b: bytes) -> Iterable[Tuple[bytes, bytes, int, int]]:
    i = 8
    while i + 12 <= len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        fine = i + 12 + n
        if fine > len(b):
            return
        yield b[i + 4:i + 8], b[i + 8:i + 8 + n], i, fine
        i = fine


def _autore_png(nome: bytes, corpo: bytes) -> bool:
    return nome in (b"tEXt", b"iTXt", b"zTXt") and corpo.split(b"\0", 1)[0].lower() in (b"author", b"artist")


def esamina(p: str) -> dict:
    """{"file", "personali": [...], "metodo": [...], "marcature": [...], "errore"?}"""
    est = os.path.splitext(p)[1].lower()
    d: dict = {"file": p, "personali": [], "metodo": [], "marcature": []}
    try:
        if os.path.getsize(p) > TETTO_PESO:
            return {**d, "errore": "oltre 200 MB, non letto"}
        b = Path(p).read_bytes()
    except OSError as e:
        return {**d, "errore": str(e)}
    testi = [b] if est in TESTI else []
    d["marcature"] = marcature(b)
    if est in OFFICE:
        try:
            with zipfile.ZipFile(p) as z:
                for nome in z.namelist():
                    x = z.read(nome)
                    d["marcature"] += [m for m in marcature(x) if m not in d["marcature"]]
                    if nome.endswith((".xml", ".rels")):
                        testi.append(x)
                        if re.search(rb"<w:(?:ins|del)\s[^>]*w:author=", x):
                            d["personali"].append("revisioni con il nome di chi le ha fatte")
                        if re.search(r"(?:^|/)comments?[^/]*\.xml$", nome):
                            d["personali"].append("commenti")
                for parte, campo, cosa in _CAMPI_OFFICE:
                    if parte in z.namelist():
                        m = _campo(z.read(parte).decode("utf-8", "replace"), campo)
                        if m and m.group(2).strip():
                            d["personali"].append(f"{cosa}: {m.group(2).strip()}")
        except (zipfile.BadZipFile, RuntimeError, OSError) as e:
            return {**d, "errore": f"non si apre: {e}"}
    elif est == ".pdf":
        for m in re.finditer(rb"/Author\s*\(((?:\\.|[^\\)]){1,200})\)", b):
            d["personali"].append("autore: " + m.group(1).decode("latin-1"))
    elif est == ".png" and b[:8] == b"\x89PNG\r\n\x1a\n":
        for nome, corpo, _, _ in _pezzi_png(b):
            if _autore_png(nome, corpo):
                d["personali"].append("autore: " + corpo.split(b"\0")[-1].decode("utf-8", "replace"))
            elif nome == b"eXIf":
                d["personali"].append("dati EXIF (fotocamera, forse il luogo)")
    elif est in (".jpg", ".jpeg") and b"Exif\0\0" in b[:65536]:
        d["personali"].append("dati EXIF (fotocamera, forse il luogo)")
    for t in testi:
        for m in _CASA.finditer(t):
            d["personali"].append("cartella di casa di " + m.group(1).decode("ascii"))
        for m in _METODO.finditer(t):
            d["metodo"].append("nomina " + m.group(0).decode("ascii").rstrip("\\/"))
    for k in ("personali", "metodo"):
        d[k] = list(dict.fromkeys(d[k]))
    return d


def pulisci(p: str) -> int:
    est = os.path.splitext(p)[1].lower()
    d = esamina(p)
    if d.get("errore"):
        print(f"{p}: {d['errore']}", file=sys.stderr)
        return 1
    if est not in OFFICE + (".png",):
        print(f"{p}: so pulire solo docx, xlsx, pptx e png. Gli altri si correggono nell'app che li ha fatti.",
              file=sys.stderr)
        return 1
    if est == ".png" and d["marcature"]:
        print(f"{p}: ha {', '.join(d['marcature'])}. Cambiarlo romperebbe la credenziale: resta com'è.", file=sys.stderr)
        return 1
    copia = p[:-len(est)] + ".pulito" + p[-len(est):]
    if os.path.lexists(copia):
        print(f"{copia} c'è già: non lo riscrivo.", file=sys.stderr)
        return 1
    if est == ".png":
        b = Path(p).read_bytes()
        fuori = b[:8]
        for nome, corpo, i, fine in _pezzi_png(b):
            if not _autore_png(nome, corpo):
                fuori += b[i:fine]
        Path(copia).write_bytes(fuori)
    else:
        with zipfile.ZipFile(p) as z, zipfile.ZipFile(copia, "x") as w:
            for info in z.infolist():
                x = z.read(info.filename)
                for parte, campo, _ in _CAMPI_OFFICE:
                    if info.filename == parte:
                        t = x.decode("utf-8")
                        m = _campo(t, campo)
                        if m:
                            x = (t[:m.start(2)] + t[m.end(2):]).encode("utf-8")
                w.writestr(info, x, compress_type=info.compress_type)
    dopo = esamina(copia)
    tolti = [x for x in d["personali"] if x not in dopo["personali"]]
    print(f"Scritto {copia}. Tolti: {', '.join(tolti) or 'niente'}.")
    if dopo["personali"]:
        print(f"Restano, da togliere nell'app: {', '.join(dopo['personali'])}.")
    if dopo["marcature"]:
        print(f"Restano, e devono restare: {', '.join(dopo['marcature'])}.")
    return 0


# --- I comandi ----------------------------------------------------------------------------------------------

def _opzioni(argv: List[str], con_valore: Tuple[str, ...], segni: Tuple[str, ...]) -> Optional[Tuple[List[str], dict]]:
    liberi, opz, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a in con_valore:
            if i + 1 >= len(argv):
                return None
            opz[a] = argv[i + 1]
            i += 2
        elif a in segni:
            opz[a] = "1"
            i += 1
        elif a.startswith("--"):
            return None
        else:
            liberi.append(a)
            i += 1
    return liberi, opz


def main(argv: List[str]) -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    comando = argv[0] if argv else ""
    regole = {"prepara": (("--da", "--committente", "--revisione", "--fuori", "--salva"), ("--json",)),
              "registra": (("--da",), ()), "controlla": ((), ("--json",)), "pulisci": ((), ())}
    letto = _opzioni(argv[1:], *regole[comando]) if comando in regole else None
    if letto is None or not letto[0] or (comando in ("registra", "pulisci") and len(letto[0]) != 1):
        print(USO, file=sys.stderr)
        return 2
    bersagli, opz = letto
    mancano = [b for b in bersagli if not os.path.exists(b)]
    if mancano:
        print(f"Non c'è: {', '.join(mancano)}", file=sys.stderr)
        return 1
    try:
        da = dt.datetime.fromisoformat(opz["--da"]).timestamp() if "--da" in opz else \
            (dt.datetime.now() - dt.timedelta(days=90)).timestamp()
    except ValueError:
        print("--da vuole una data AAAA-MM-GG", file=sys.stderr)
        return 2
    if comando == "pulisci":
        return pulisci(bersagli[0])
    if comando == "registra":
        n = registra(radice_orsa(), bersagli[0], da, elenco(bersagli))
        print(f"Registro di provenienza: {n} scritture nuove in {_corto(_registro(radice_orsa()))}.")
        return 0
    if comando == "controlla":
        esiti = [esamina(f) for f in elenco(bersagli)]
        if "--json" in opz:
            print(json.dumps(esiti, ensure_ascii=False, indent=1))
        else:
            for d in esiti:
                for k, nome in (("personali", "dati personali"), ("metodo", "metodo"), ("marcature", "marcature, restano")):
                    if d[k]:
                        print(f"{d['file']}: {nome}: {', '.join(d[k])}")
                if d.get("errore"):
                    print(f"{d['file']}: {d['errore']}")
            print(f"{len(esiti)} file guardati, {sum(1 for d in esiti if d['personali'] or d['metodo'])} da sistemare.")
        return 1 if any(d["personali"] or d["metodo"] or d.get("errore") for d in esiti) else 0
    d = raccogli(bersagli, da)
    d["committente"] = opz.get("--committente") or d["committente"]
    if "--json" in opz:
        print(json.dumps(d, ensure_ascii=False, indent=1))
        return 0
    testo = bozza(d, opz.get("--revisione", ""), opz.get("--fuori", ""))
    if "--salva" in opz:
        try:
            with open(opz["--salva"], "x", encoding="utf-8", newline="\n") as h:
                h.write(testo)
        except OSError as e:
            print(f"Non ho scritto {opz['--salva']}: {e}", file=sys.stderr)
            return 1
        print(f"Scritta {opz['--salva']}")
    else:
        print(testo)
    if DA_CHIEDERE in testo:
        print(f"Restano {testo.count(DA_CHIEDERE)} risposte della persona, segnate {DA_CHIEDERE}.")
    if d["commit"]:
        print(f"Per te, non per il cliente: {d['commit_ia']} commit su {d['commit']} portano la firma di Claude.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
