#!/usr/bin/env python3
"""LV01-LV08: `arturo lavoro`, la forma di un lavoro che torna e i dati già dati (2/1/2027, #7816).

LV01 forma scrive una scheda, la stessa richiesta la aggiorna e tiene ciò che non è ridetto; una gemella si segnala;
LV02 senza --come, con un id inventato, con una forma troppo lunga o con un grado che non c'è esce con un errore e non scrive;
LV03 dato scrive più coppie insieme con chi, fonte e data; un valore nuovo dice quello di prima; una coppia storta non ne scrive nessuna;
LV04 a memoria spenta non scrive e non stampa; un segreto o il numero di una carta non si scrivono (exit 5), né per il
     nome del dato né per come sono scritti; PEC, IBAN, telefono, partita IVA e codici di fattura sì;
LV05 il messaggio che nomina il lavoro porta la forma, una volta per sessione, col grado di autonomia; un altro messaggio no;
LV06 un modulo da riempire porta i NOMI dei dati e mai un valore; un messaggio che non c'entra non porta nemmeno i nomi;
LV07 "voglio sempre", una PEC dettata e un modulo invitano a scrivere; una domanda qualunque e del codice che non compila no;
     una scheda rotta e un messaggio enorme tacciono;
LV08 l'hook del messaggio, `arturo`, /fine, metodo, riferimento e privacy ne parlano.

--avvelena rompe una regola per volta ed esce 0 solo se il suo caso diventa rosso.
Senza rete né Claude: una HOME di prova. Solo libreria standard.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_esiti  # noqa: E402

CASI = ["LV01", "LV02", "LV03", "LV04", "LV05", "LV06", "LV07", "LV08"]
TOKEN = test_esiti.TOKEN
IBAN, PEC, TEL = "IT00F0123403200000000123456", "farodicarta@pec.example", "0382 555014"


class Lab(test_esiti.Lab):
    def lavoro(self, *a):
        return subprocess.run([sys.executable, "-B", str(self.repo / "bin" / "lavori.py"), *a], env=self.env, capture_output=True,
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace", timeout=60)

    def fatto(self, *a):
        r = self.lavoro(*a)
        assert r.returncode == 0, f"{a} esce {r.returncode}: {r.stderr[-300:]}"
        return r.stdout

    def file(self, tipo) -> list:
        return sorted((self.cl / "data" / "memory" / tipo).glob("*.json"))

    def dati(self):
        return self.fatto("dato", f"PEC={PEC}", f"Telefono={TEL}", f"IBAN={IBAN}", "--di", "Il Faro di Carta", "--fonte", "detto dalla persona")


def lv01(lab: Lab):
    lab.fatto("forma", "Catalogo di progetti", "--come", "anno;cliente", "--da-solo", "prepara", "--parole", "elenco")
    lab.fatto("forma", "catalogo  di PROGETTI", "--come", "anno;cliente;stato")
    if len(lab.file("lavori")) != 1:
        return f"{len(lab.file('lavori'))} schede invece di una"
    e = json.loads(lab.file("lavori")[0].read_text(encoding="utf-8"))
    if e["come"] != "anno;cliente;stato" or e["da_solo"] != "prepara" or e["parole"] != "elenco" or not e.get("data"):
        return f"scheda non aggiornata: {e}"
    return None if "simile" in lab.fatto("forma", "catalogo libri", "--come", "titolo") else "una scheda gemella nasce in silenzio"


def lv02(lab: Lab):
    for a, atteso in ((("catalogo",), 2), (("catalogo", "--come", "x", "--id", "mai-visto"), 3), (("catalogo", "--come", "x", "--id", "../fuori"), 2),
                      (("catalogo", "--come", "x" * 900), 2), (("catalogo", "--come", "x", "--da-solo", "sempre"), 2)):
        r = lab.lavoro("forma", *a)
        if r.returncode != atteso:
            return f"{[p[:20] for p in a]} esce {r.returncode}, atteso {atteso}"
    return "ha scritto lo stesso" if lab.file("lavori") else None


def lv03(lab: Lab):
    lab.dati()
    if len(lab.file("dati")) != 3:
        return f"{len(lab.file('dati'))} dati invece di tre"
    detto = lab.fatto("dati", "pec")
    if PEC not in detto or "detto dalla persona" not in detto or "Il Faro di Carta" not in detto or IBAN in detto:
        return f"dati pec: {detto!r}"
    if PEC not in lab.fatto("dato", "pec=nuova@pec.example", "--di", "il faro di carta", "--data", "2026-05-02") or len(lab.file("dati")) != 3:
        return "un valore nuovo non dice quello di prima, o raddoppia il dato"
    if "02/05/2026" not in lab.fatto("dati", "pec"):
        return "la data del dato si perde"
    for a in (("Sede=via Roma 1", "CAP"), ("Sede=via Roma 1", "--data", "ieri")):
        if lab.lavoro("dato", *a).returncode != 2 or len(lab.file("dati")) != 3:
            return f"{a} scrive a metà"
    ident = lab.file("dati")[0].stem
    lab.fatto("togli", ident)
    return None if len(lab.file("dati")) == 2 and lab.lavoro("togli", "../x").returncode == 3 else "togli non toglie, o esce male"


def lv04(lab: Lab):
    for a in (("dato", "Carta=4111 1111 1111 1111"), ("dato", f"Accesso={TOKEN}"), ("forma", "sito", "--come", f"usa {TOKEN}"),
              ("dato", "password wifi=Gatto2026!"), ("dato", "PIN bancomat=4821"), ("dato", "Codice di accesso=portone"),
              ("dato", "Carta=4111.1111.1111.1111"), ("dato", "Carta=4111 1111 1111 1111 scade 12/28"),
              ("dato", "Nota=la password è Gatto2026!"), ("dato", "Sede=Pavia", "--fonte", "la password è Gatto2026!"),
              ("forma", "sito", "--come", "entra con la password Gatto2026!")):
        r = lab.lavoro(*a)
        if r.returncode != 5 or lab.file("dati") or lab.file("lavori"):
            return f"{a}: un segreto esce {r.returncode}"
    lab.fatto("dato", "PEC=" + PEC, "Telefono=+39 0382 555014", "IBAN=IT60 X054 2811 1010 0000 0123 456", "Partita IVA=12345678903",
              "Codice fiscale=RSSMRA80A01F205X", "Codice univoco=M5UXCR1", "Codice destinatario=0000000")
    lab.fatto("forma", "catalogo", "--come", "anno;cliente")
    lab.env["ARTURO_MEMORIA"] = "0"
    if lab.lavoro("dato", "PEC=a@b.example").returncode != 4 or lab.lavoro("forma", "x y", "--come", "z").returncode != 4:
        return "a memoria spenta scrive"
    return "a memoria spenta il messaggio porta la forma" if lab.blocco("fammi il catalogo, lo voglio sempre così") else None


def lv05(lab: Lab):
    lab.fatto("forma", "catalogo di progetti", "--come", "anno;cliente;stato", "--da-solo", "prepara", "--parole", "elenco, archivio")
    lab.fatto("forma", "CV", "--come", "una pagina")
    detto = lab.blocco("qui ci sono altri miei progetti, fammi il catalogo anche di questi", "a")
    if "anno;cliente;stato" not in detto or "aspetta il sì" not in detto:
        return f"la forma non torna: {detto!r}"
    if "anno;cliente" in lab.blocco("ancora il catalogo", "a"):
        return "la forma torna due volte nella stessa sessione"
    if "anno;cliente" not in lab.blocco("mi serve un elenco", "b"):
        return "gli altri nomi del lavoro non contano"
    if "una pagina" not in lab.blocco("aggiorna il cv", "c"):
        return "un nome corto non torna"
    if lab.blocco("a che punto sono i progetti?", "d"):
        return "una parola sola che non è il nome porta la forma"
    return None


def lv06(lab: Lab):
    lab.dati()
    for frase in ("Compilami il modulo che c'è qui, è per la mia associazione.", "metti la pec in fondo alla lettera", "qui servono i miei dati"):
        detto = lab.blocco(frase, "")
        if "PEC" not in detto or "Il Faro di Carta" not in detto:
            return f"{frase!r} non porta i nomi: {detto!r}"
        if any(v in detto for v in (IBAN, PEC, TEL)):
            return f"{frase!r} porta un valore"
    for frase in ("scrivi un invito alla festa di primavera della mia associazione", "che tempo fa domani?"):
        if lab.blocco(frase, ""):
            return f"{frase!r} porta i dati: {lab.blocco(frase, '')!r}"
    detto = lab.fatto("elenco")
    return "elenco stampa un valore" if IBAN in detto or "IBAN" not in detto else None


def lv07(lab: Lab):
    for frase, segno in (("Voglio sempre queste colonne: anno, cliente", "FORMA:"), ("d'ora in poi i rapporti in una pagina", "FORMA:"),
                         ("il riepilogo preparalo senza chiedermi niente", "--da-solo prepara"),
                         ("la PEC della mia associazione è a@pec.example", "DATI:"), ("il telefono è 0382 555014", "DATI:"),
                         ("compilami la domanda di contributo", "DATI:")):
        if segno not in lab.blocco(frase, ""):
            return f"non vede niente in {frase!r}"
    for frase in ("come funziona la pec?", "il progetto non compila, sistema il modulo", "vorrei un testo breve", "che ore sono?"):
        if lab.blocco(frase, ""):
            return f"vede qualcosa in {frase!r}"
    lab.fatto("forma", "catalogo", "--come", "anno;cliente")
    (lab.file("lavori")[0].parent / "rotta.json").write_text("{", encoding="utf-8")
    (lab.file("lavori")[0].parent / "altra.json").write_text('{"lavoro": "catalogo", "come": null, "aggiornato": "2027"}', encoding="utf-8")
    righe = [r for r in lab.blocco("un catalogo", "z").splitlines() if r.startswith("- ")]
    if len(righe) != 1 or "anno;cliente" not in righe[0]:
        return f"una scheda rotta ferma le altre, o esce anche lei: {righe}"
    return "un messaggio enorme porta la forma" if lab.blocco("catalogo " * 2000, "y") else None


def lv08(lab: Lab):
    lab.fatto("forma", "catalogo", "--come", "anno;cliente")
    r = subprocess.run([sys.executable, "-B", str(lab.repo / "hooks" / "inject-now.py")], env=lab.env, capture_output=True,
                       input=json.dumps({"prompt": "fammi il catalogo", "session_id": "h1"}), encoding="utf-8", errors="replace", timeout=60)
    if r.returncode or "LAVORO CHE TORNA" not in r.stdout:
        return f"l'hook del messaggio non porta la forma: {r.returncode} {(r.stdout + r.stderr)[-200:]}"
    for f, pezzo in (("bin/chiusura.py", "arturo lavoro forma"), ("shared/metodo-casi.md", "`arturo lavoro forma"),
                     ("docs/riferimento.md", "`arturo lavoro`"), ("docs/privacy.md", "`data/memory/dati/`")):
        if pezzo not in (lab.repo / f).read_text(encoding="utf-8"):
            return f"{f} non parla di arturo lavoro"
    r = subprocess.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), "lavoro", "elenco"], env=lab.env,
                       capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    return None if "anno;cliente" in r.stdout else f"arturo lavoro elenco: {(r.stdout + r.stderr)[-200:]}"


FUNZIONI = dict(zip(CASI, (lv01, lv02, lv03, lv04, lv05, lv06, lv07, lv08)))
F = "bin/lavori.py"
VELENI = [
    ("LV01", F, 'dict(prima or {"da_solo": "chiedi"})', '{"da_solo": "chiedi"}'),
    ("LV01", F, '    if gemelli and not prima:', '    if False:'),
    ("LV02", F, '    if prima is None and not (parole_di(lavoro) and come):', '    if False:'),
    ("LV02", F, '    if len(come) > MASSIMO_COME:', '    if False:'),
    ("LV02", F, '    if a.id and prima is None:', '    if False:'),
    ("LV03", F, '" · prima era {vecchio[\'valore\']}"', '""'),
    ("LV03", F, '        pronti.append((chiave(nome, di), e))', '        pronti.append((chiave(nome, di), e)); scrivi("dati", chiave(nome, di), e)'),
    ("LV03", F, 'a.data or time.strftime("%Y-%m-%d")}', 'time.strftime("%Y-%m-%d")}'),
    ("LV04", F, '        if motivo:', '        if False:'),
    ("LV04", F, 'credenziali.perche_no(valore, nome) or', 'credenziali.perche_no(valore) or'),
    ("LV04", F, ' or credenziali.perche_no(f"{di} {una_riga(a.fonte)}")', ''),
    ("LV04", F, '    if segreto:', '    if False:'),
    ("LV04", "bin/credenziali.py", '    if carta(testo):', '    if False:'),
    ("LV04", "bin/credenziali.py", '    if nome and NOME_SEGRETO.search(nome):', '    if False:'),
    ("LV04", F, '    return bool(sospetti)', '    return False'),
    ("LV04", F, 'or modulo) or not accesa():', 'or modulo):'),
    ("LV04", F, '    if a.cmd in ("forma", "dato") and not accesa():', '    if False:'),
    ("LV05", F, 'nuovi_per(sessione, che_tornano(testo, leggi("lavori"))[:MASSIMO_LAVORI])', 'che_tornano(testo, leggi("lavori"))'),
    ("LV05", F, ' | radici_di(e.get("parole") or "")', ''),
    ("LV05", F, '        if voto >= 2:', '        if voto >= 1:'),
    ("LV05", F, 'if len(p) >= 2 and p not in VUOTE_PIANE]', 'if len(p) >= 4 and p not in VUOTE_PIANE]'),
    ("LV06", F, 'solo i nomi: {nomi_dei_dati(dati)}.', 'solo i nomi: {[riga_dato(e) for e in dati]}.'),
    ("LV06", F, '    if dati and (modulo or nominati):', '    if dati:'),
    ("LV06", F, '    if dati and (modulo or nominati):', '    if dati and modulo:'),
    ("LV07", F, '(?<!non )', ''),
    ("LV07", F, '    if preferenza:', '    if False:'),
    ("LV07", F, 'all(isinstance(e.get(c), str) and e[c] for c in campi)', 'all(c in e for c in campi)'),
    ("LV08", "bin/esiti.py", 'for r in lavori.blocco(testo, str(d.get("session_id") or "")):', 'for r in []:'),
    ("LV08", "bin/arturo", '    "lavoro": ("lavori"', '    "mestiere": ("lavori"'),
]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    p.add_argument("--avvelena", action="store_true")
    a = p.parse_args()
    return test_esiti.esegui(a.repo, a.avvelena, "lavori", CASI, FUNZIONI, VELENI, Lab)


if __name__ == "__main__":
    raise SystemExit(main())
