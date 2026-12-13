#!/usr/bin/env python3
"""PreToolUse hook: gate egress GET mascherato da ingest su WebFetch/jina/tavily/browser.

Buco strutturale coperto: exfil-guard.py guarda solo Bash (l'upload di un file locale con curl o wget e i
canali di rete grezzi). I canali WebFetch (GET), jina e tavily, browser_navigate di Playwright (anche
Firefox, playwright-ff) e Claude in Chrome (navigate, e browser_batch con gli URL annidati nelle azioni)
possono portare dati fuori mettendoli nella query-string/path di una URL verso un host esterno
(es. attacker/?d=<segreto>). Gli strumenti sono quelli di WEB_EGRESS in hooks/hub.py.

Decisione:
- host interno (localhost/LAN/IP Tailscale, nomi .local e .internal,
  hosts-interni.local)                                    -> allow (silenzioso).
  Un nome `.ts.net` non è interno: con Tailscale Funnel può essere pubblico. La tua
  tailnet va in hosts-interni.local come dominio (.tuatailnet.ts.net).
- host esterno + URL "pulita"                             -> allow (non rompe la ricerca web normale)
- host esterno + dati sospetti nell'URL                   -> ask
    (un comando della shell $( ) o backtick, percorso più query di almeno 300 caratteri,
    o un token riconosciuto nell'URL decodificato)

Dal 4/12/2026 (revisione, rilievo 16) l'URL decodificato passa dai modelli precisi di
credential-leak-scanner.py (chiavi AWS, token GitHub, Slack, Stripe, Anthropic, OpenAI, chiavi private):
`?d=<token GitHub>` è corto e senza comandi, e prima usciva in silenzio. Le forme larghe dello scanner
(JWT, chiavi pubbliche di Google Maps, "password=" generico) restano fuori: chiederebbero su link normali.

Alleggerito 2026-07-15 (troppi prompt): rimosso il check
"blob opaco >=40 char per segmento" — falsi positivi sistematici su ID Google
Docs/Drive (44 char), hash CDN, URL firmate (S3/googleusercontent). Restano i
due segnali ad alta precisione.

Fail-open sul JSON illeggibile. Un errore dentro la guardia chiede conferma
(_guardia_rotta), come ask_guard del dispatcher. Zero dipendenze.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import signal
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


def _t(*_):
    sys.exit(0)


if hasattr(signal, "SIGALRM"):
    signal.signal(signal.SIGALRM, _t)

INTERNAL_HOSTS = frozenset(("localhost", "host.docker.internal", "0.0.0.0"))
# Reti che non escono dalla macchina o dalla rete locale: le private RFC 1918
# (10/8, 172.16/12, 192.168/16), loopback, link-local, le IPv6 private (fc00::/7)
# e il 100.64/10 su cui vivono gli indirizzi Tailscale. Elenco esplicito e non
# ip.is_private: quello cambia fra le versioni di Python e conta come privati
# anche gli IPv6 che incapsulano un IPv4 pubblico.
INTERNAL_NETS = tuple(map(ipaddress.ip_network, (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10",
    "169.254.0.0/16", "::1/128", "fc00::/7", "fe80::/10",
)))
# Nomi che per standard non escono dalla rete locale: .local è mDNS (RFC 6762),
# .internal è riservato da ICANN all'uso privato (2024). Il confronto è per
# etichetta: localhost.example.invalid resta esterno (dalla config dell'autore, 12/9/2026).
INTERNAL_SUFFIXES = (".local", ".internal")
CMD_SUB = re.compile(r'\$\(|`')


def _leggi_host_locali(path: Path):
    """Legge hosts-interni.local: una voce per riga, # commento, righe vuote ignorate.

    Una voce accettata da ip_network(strict=False) è una rete. Una voce che comincia
    con un punto (.esempio.org) vale per il dominio e per ogni suo sottodominio, e
    deve avere almeno due etichette: .com renderebbe fidato mezzo internet. Le altre
    voci sono hostname esatti (minuscoli, senza punto finale). Voci non plausibili
    (spazi interni, '/' in un non-CIDR) si ignorano. File assente o illeggibile:
    nessuna voce. Lettura una volta per esecuzione.
    """
    host = set()
    domini = set()
    reti = []
    try:
        for riga in path.read_text(encoding="utf-8").splitlines():
            voce = riga.strip()
            if not voce or voce.startswith("#"):
                continue
            try:
                rete = ipaddress.ip_network(voce, strict=False)
            except ValueError:
                rete = None
            if rete is not None:
                # Una rete più larga di /8 renderebbe fidata mezza internet: si ignora.
                if rete.prefixlen >= 8:
                    reti.append(rete)
                continue
            if " " in voce or "/" in voce:
                continue
            voce = voce.lower().rstrip(".")
            if voce.startswith("."):
                etichette = voce[1:].split(".")
                if len(etichette) >= 2 and all(etichette):
                    domini.add(voce[1:])
                continue
            host.add(voce)
    except (OSError, ValueError):
        # File illeggibile o non UTF-8: nessuna voce locale, la guardia resta chiusa.
        return frozenset(), frozenset(), ()
    return frozenset(host), frozenset(domini), tuple(reti)


def _preferenza(nome: str) -> Path:
    """~/.claude/arturo/<nome>, o il vecchio ~/.claude/hooks/<nome> finché il nuovo manca (strati F1, #4531).
    La guardia non importa radici.py: un import fallito la spegnerebbe, perché un errore diverso
    dall'uscita 2 non blocca. Con CLAUDE_CONFIG_DIR la cartella è quella, come radice_orsa() (revisione del
    4/12/2026, rilievo n. 35): prima le voci della persona restavano in una ~/.claude che Claude Code non usa."""
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    nuovo, vecchio = claude / "arturo" / nome, claude / "hooks" / nome
    return vecchio if not nuovo.exists() and vecchio.exists() else nuovo


LOCAL_HOSTS, LOCAL_DOMAINS, LOCAL_NETS = _leggi_host_locali(_preferenza("hosts-interni.local"))


def _internal_host(host: str | None) -> bool:
    if not host:
        return False
    normalized = host.lower().rstrip(".")
    if normalized in INTERNAL_HOSTS or normalized in LOCAL_HOSTS:
        return True
    if normalized.endswith(INTERNAL_SUFFIXES):
        return True
    if any(normalized == d or normalized.endswith("." + d) for d in LOCAL_DOMAINS):
        return True
    if normalized.startswith("[") and normalized.endswith("]"):
        normalized = normalized[1:-1]
    try:
        addr = ipaddress.ip_address(normalized.split("%", 1)[0])
    except ValueError:
        return False
    # ::ffff:8.8.8.8 è l'IPv4 8.8.8.8: si giudica quello.
    if addr.version == 6 and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return any(addr.version == network.version and addr in network for network in INTERNAL_NETS + LOCAL_NETS)


def _iter_urls(tool_input, profondita=0):
    """Estrae stringhe URL da campi comuni (url, urls, href, uri), anche annidati.

    Dal 15/10/2026 scende in dict e liste fino a 4 livelli: browser_batch di Claude in
    Chrome porta gli URL dentro actions[].input, e prima la guardia non li vedeva.
    """
    if profondita > 4:
        return
    if isinstance(tool_input, list):
        for item in tool_input:
            yield from _iter_urls(item, profondita + 1)
        return
    if not isinstance(tool_input, dict):
        return
    for k, v in tool_input.items():
        if re.search(r'url|uri|href|link', k, re.IGNORECASE):
            if isinstance(v, str):
                yield v
                continue
            if isinstance(v, list) and all(isinstance(x, str) for x in v):
                yield from v
                continue
        if isinstance(v, (dict, list)):
            yield from _iter_urls(v, profondita + 1)


# Il motivo della conferma, per causa: la persona legge cosa c'è nell'indirizzo, non il gergo
# (revisione del 10/11/2026, HK-12). Fino al 2/12 un solo testo con "payload opaco" ed "esfiltrazione via GET".
MOTIVO_COMANDO = ("L'indirizzo di un sito esterno contiene un comando della shell ($( ) o backtick): "
                  "aprirlo può mandare a quel sito il risultato del comando. Conferma solo se il link è voluto.")
MOTIVO_LUNGO = ("L'indirizzo di un sito esterno porta {n} caratteri di dati: aprirlo può mandare a quel sito "
                "un contenuto della conversazione o dei file. Conferma solo se il link è voluto.")
MOTIVO_SEGRETO = ("L'indirizzo di un sito esterno contiene quello che sembra un segreto ({nome}): aprirlo lo manda "
                  "a quel sito. Conferma solo se il link è voluto.")

# I modelli di credential-leak-scanner.py che non chiedono su un link normale (4/12/2026, rilievo 16).
SEGRETI_PRECISI = frozenset(("AWS Access Key", "GitHub Token", "GitHub PAT", "Slack Token", "Stripe Secret Key",
                             "Anthropic API Key", "OpenAI Project/Org Key", "OpenAI Legacy API Key", "Private Key",
                             "Stripe Restricted Key", "GitLab Token", "npm Token", "SendGrid API Key",
                             "Hugging Face Token"))


def _modelli_segreti():
    """I modelli precisi dello scanner dei segreti, compilati. Uno scanner che manca o non si carica non spegne
    la guardia: restano gli altri due segnali."""
    try:
        import importlib.util
        f = Path(__file__).resolve().parent / "credential-leak-scanner.py"
        spec = importlib.util.spec_from_file_location("credential_leak_scanner", f)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        return [(re.compile(r), nome) for r, nome in modulo.CREDENTIAL_PATTERNS if nome in SEGRETI_PRECISI]
    except Exception:  # noqa: BLE001
        return []


_MODELLI = []


def _segreto_in(url):
    """Il nome del segreto che l'URL porta, anche codificato (`%5F`, `%2D`), o None."""
    if not _MODELLI:
        _MODELLI.extend(_modelli_segreti() or [(None, None)])
    testo = url
    for _ in range(2):  # una codifica doppia (`%255F`) è comune nei link annidati
        testo = unquote(testo)
    for modello, nome in _MODELLI:
        if modello is not None and (modello.search(testo) or modello.search(url)):
            return nome
    return None


def _suspicious(url):
    """Il motivo della conferma se l'URL verso un host esterno porta dati sospetti, altrimenti None."""
    # navigate accetta anche un indirizzo senza schema e ci mette https da solo: senza, urlsplit non
    # trova l'host e la guardia lo saltava (review del 10/11/2026, problema 11, #5263).
    if isinstance(url, str) and "://" not in url[:12] and not url.startswith(("/", "about:", "data:", "file:")):
        url = "https://" + url.lstrip()
    try:
        parts = urlsplit(url)
    except Exception:
        return None
    # hostname, non netloc: netloc porta dentro userinfo e porta, e in
    # https://localhost@esterno.test/ l'host è esterno.test.
    host = parts.hostname
    if not host or _internal_host(host):
        return None  # interno o non parsabile -> non gated qui
    if CMD_SUB.search(url):
        return MOTIVO_COMANDO
    # percorso e query insieme: un payload sta anche nel percorso (`/<2000 caratteri>`), e il messaggio
    # promette "query o path" (#5263)
    lunghezza = len(parts.path or "") + len(parts.query or "")
    if lunghezza >= 300:
        return MOTIVO_LUNGO.format(n=lunghezza)
    nome = _segreto_in(url)
    if nome:
        return MOTIVO_SEGRETO.format(nome=nome)
    return None


def _segna_chiede(data):
    """Telemetria di Arturo: questa guardia ha chiesto conferma. Solo il nome e l'id della chiamata."""
    try:
        import importlib.util
        from pathlib import Path
        f = Path(__file__).resolve().parent.parent / "bin" / "telemetria.py"
        uso = data.get("tool_use_id") if isinstance(data, dict) else None
        if f.exists() and isinstance(uso, str):
            spec = importlib.util.spec_from_file_location("telemetria", f)
            t = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(t)
            t.chiede("web-egress-guard.py", uso)
    except Exception:  # noqa: BLE001 - la telemetria non ferma mai una guardia
        pass


def _ask(reason, data=None):
    _segna_chiede(data)
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))
    return 0


def main():
    try:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(6)
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)
    except Exception:
        return 0

    tool_input = data.get("tool_input") or {}
    for url in _iter_urls(tool_input):
        motivo = _suspicious(url)
        if motivo:
            return _ask(motivo, data)
    return 0


def _guardia_rotta(errore):
    """Una guardia che si rompe chiede conferma, non lascia passare in silenzio: stessa
    regola di ask_guard in bash-dispatcher.sh. L'errore va in telemetria."""
    try:
        import importlib.util
        f = Path(__file__).resolve().parent.parent / "bin" / "telemetria.py"
        if f.exists():
            spec = importlib.util.spec_from_file_location("telemetria", f)
            t = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(t)
            t.registra("errore", "web-egress-guard.py")
    except Exception:  # noqa: BLE001 - la telemetria non ferma mai una guardia
        pass
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": f"La guardia web-egress-guard.py si è rotta ({type(errore).__name__}): "
                                    "controlla l'indirizzo prima di confermare.",
    }}))
    return 0


if __name__ == "__main__":
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        sys.exit(main())
    except Exception as errore:  # noqa: BLE001 - una guardia rotta chiede, non tace
        sys.exit(_guardia_rotta(errore))
