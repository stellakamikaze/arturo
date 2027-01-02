"""Le forme in cui una password o una chiave compare in un testo, e come toglierle (revisione del 23/12/2026).

Le usano bin/segnala.py, prima che una segnalazione parta, e bin/salva-automatico.py, prima che una sessione entri in un
handoff. I segreti con una forma certa (hooks/credential-leak-scanner.py) fermano la segnalazione; qui stanno quelli
che si riconoscono dal contesto, "password=…", "la password è …", "curl -u utente:…", e i token che lo scanner non ha.

Di ogni forma il primo gruppo resta, perché dice dove stava il segreto, e il resto diventa SEGNO. Ripassare un testo
già pulito non lo cambia: bin/segnala.py lo pretende prima dell'invio.
Restano le parole che somigliano: max_tokens=4096, sort --key=2, keyboard=it, "la chiave è cambiata" (S14).

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import re

SEGNO = "[credenziale]"
_VALORE = r"(\"[^\"\n]*\"|'[^'\n]*'|(?!\[)[^\s\"'`,;&]+(?:&(?![\w.-]+=)[^\s\"'`,;&]+)*)"
# I segreti dalla forma certa restano nel testo per lo scanner, che ferma l'invio invece di ripulirlo (SA05).
_CERTI = r"(?!gh[pousr]_|github_pat_|sk-(?:ant|proj|org|svcacct|admin)-|[sr]k_|xox|glpat-|npm_|SG\.|hf_|AKIA|ASIA|eyJ|AIza)"
# Un valore che dice da solo di non essere una parola: una cifra o un segno in mezzo. Una versione (v0.2.47) e un
# percorso non lo sono. Il punto e la virgola della frase restano fuori.
_STRANO = (_CERTI + r"(?![\[/~<]|v?\d+(?:\.\d+)+\b)(?=[^\s]*(?:\d|[!@#$%^*+=?][^\s\"'`,;.)]))(?=[^\s]*[A-Za-z])"
           r"[^\s\"'`,;()\[\]]*[^\s\"'`,;.:()\[\]]")
# Una chiave lunga può non avere cifre: allora ha maiuscole e minuscole mescolate.
_MISTO = _CERTI + r"(?=[^\s\"']*(?:\d|(?-i:[a-z][A-Z][^\s\"']*[a-z][A-Z])))"
_NOMI = r"(?:password|passwd|passphrase|pwd|psw|pass|secret|token|api[_-]?key|access[_-]?key|private[_-]?key)"

FORME = (
    # password=…, "token": "…", api_key: …, DB_PASSWORD=, dbPassword:, PGPASSWORD= (#7523, T01); "bypass: 3" resta.
    re.compile(r"(?i)(?<![\w-])((?:[a-z0-9]{1,40}[_.-]{1,2}){0,6}_{0,2}(?:(?-i:[a-z0-9]{1,40}(?=[A-Z])))?(?:pgpassword|password|passwd|passphrase|pwd|psw|pass|secret|"
               r"client[_-]?secret|token|access[_-]?token|"
               r"api[_-]?key|apikey|secret[_-]?key|access[_-]?key|private[_-]?key)[\"']?\s*[=:]\s*)" + _VALORE),
    # OPENAI_KEY=, ENCRYPTION_KEY=, SECRET_KEY_BASE=, MY_CREDENTIALS=: una variabile d'ambiente con un valore lungo.
    re.compile(r"(?<![\w-])((?:[A-Z][A-Z0-9]*_)+(?:KEY|KEY_BASE|CREDENTIALS?|AUTH)\s*=\s*)([\"']?" + _MISTO + r"[A-Za-z0-9+/=_.-]{12,}[\"']?)"),
    # Un'opzione della riga di comando: --password=X sempre, --password X se X non è una parola della frase.
    re.compile(r"(?i)(?<!\S)(--(?:[a-z0-9]+-)*" + _NOMI + r"=)" + _VALORE),
    re.compile(r"(?i)(?<!\S)(--(?:[a-z0-9]+-)*" + _NOMI + r"\s+)(" + _STRANO + r")"),
    re.compile(r"(?i)(\b(?:mysql|mariadb)[\w-]*\b[^\n|;]*?\s-p)(?!\[)([^\s\"']+|\"[^\"\n]*\"|'[^'\n]*')"),
    re.compile(r"(?<!\S)((?:-u|--user|--proxy-user)(?:\s+|=))(\"[^\"\n]*:[^\"\n]*\"|'[^'\n]*:[^'\n]*'|(?!\[)[^\s\"']*:[^\s\"']*)"),
    re.compile(r"(\bcurl\b[^\n]*?\s-u)(?!\[)([^\s\"':=-][^\s\"':]*:[^\s\"']+)"),
    re.compile(r"(?<!\S)(sshpass\s+-p\s*)" + _VALORE),
    re.compile(r"(?i)((?:proxy-)?authorization\s*:\s*(?:(?:bearer|basic|token|digest|apikey)\s+)?)(?!(?i:bearer|basic|token|digest|apikey)\b)" + _VALORE),
    re.compile(r"(?i)(\bbearer\s+)(" + _MISTO + r"[A-Za-z0-9._~+/=-]{16,})"),
    re.compile(r"(?i)(\b(?:set-)?cookie\s*:\s*)((?!\[)[^\s\"'=;]+=[^\n\"']+)"),
    # utente:parola@ di un indirizzo: non resta niente, un segnaposto fra quadre spezzerebbe l'indirizzo dopo.
    re.compile(r"(?i)(\b[a-z][a-z0-9+.-]*://)(?!\[)[^\s/@:\"'<>]+:[^\s/@\"'<>]+@"),
    # Il codice o la chiave in fondo a un indirizzo che resta, come http://localhost:3000/cb?code=…
    re.compile(r"(?i)([?&](?:[\w-]*(?:key|token|secret|password|signature)|code|sig|auth|session)=)((?!\[)[^\s&#\"'<>)\]]{8,})"),
    # A parole: "la password è …", "Password di accesso: …", "la chiave api è …".
    re.compile(r"(?i)(\b(?:password|passphrase|psw|parola d.ordine|codice (?:di )?accesso)\b(?:[^\n:=.,;]{0,30}?(?:\s(?:è|era|e')\s+|:\s*)|\s+))(" + _STRANO + r")(?=[\s\"'`,;.:)]|$)"),
    re.compile(r"(?i)(\b(?:chiave|token|secret|segreto|api key)\b[^\n:=.,;]{0,30}?(?:\s(?:è|era|e')\s+|:\s*))((?=[^\s]{10,})(?:" + _STRANO + r"|" + _MISTO + r"[A-Za-z0-9_-]{16,}))(?=[\s\"'`,;.:)]|$)"),
    re.compile(r"(?i)(\bpin\b(?:\s+(?:del |della )?(?:bancomat|carta|telefono|sim))?\s*(?:è|:|=)?\s*)(\d{4,8}(?![\w.-]))"),
    # I token che si riconoscono dall'inizio e che lo scanner degli hook non ha.
    re.compile(r"()((?<![\w/-])(?:GOCSPX-[\w-]{20,}|1//[\w-]{20,}|ya29\.[\w-]{20,}|shp(?:at|ca|pa|ss)_[0-9a-fA-F]{32}|do[opr]_v1_[0-9a-f]{64}\w*|"
               r"gsk_[A-Za-z0-9]{40,}|sk-or-v1-[0-9a-f]{40,}|sk-[A-Za-z0-9]{32,47}(?![A-Za-z0-9])|ntn_[A-Za-z0-9]{40,}|secret_[A-Za-z0-9]{40,}|"
               r"lin_api_[A-Za-z0-9]{30,}|r8_[A-Za-z0-9]{30,}|xai-[A-Za-z0-9]{40,}|pplx-[A-Za-z0-9]{40,}|figd_[\w-]{30,}|whsec_[A-Za-z0-9+/=]{24,}|"
               r"sb[ps]_[0-9a-f]{40}|key-[0-9a-f]{32}|pat[A-Za-z0-9]{14}\.[0-9a-f]{64}|AGE-SECRET-KEY-1[0-9A-Z]{50,}|"
               r"MII[A-Za-z0-9+/=]{40,}))"),
)


def al_posto(m) -> str:
    """Cosa resta di una credenziale trovata da una delle FORME."""
    return m.group(1) + ("" if m.group(0).endswith("@") and "://" in m.group(1) else SEGNO)


def togli(testo: str) -> tuple:
    """(testo pulito, quante credenziali ha tolto)."""
    quante = 0
    for forma in FORME:
        testo, n = forma.subn(al_posto, testo)
        quante += n
    return testo, quante


# Il nome di un dato che è un segreto qualunque valore abbia: "codice di accesso: 4821" non somiglia a una password.
NOME_SEGRETO = re.compile(r"(?i)\b(?:password|passphrase|passcode|passwd|psw|pwd|pin|puk|otp|cvv2?|cvc2?|token|api[ _-]?key|"
                          r"chiave (?:api|privata)|(?:parola|frase) (?:d.ordine|di sicurezza|di recupero)|"
                          r"codic[ei] (?:di |d.)?(?:accesso|sicurezza|recupero|sblocco))\b")
# Una carta: 15-19 cifre con spazi, punti o trattini in mezzo. Le cifre di un IBAN seguono una lettera o altre cifre.
_CARTA = re.compile(r"(?<![\dA-Za-z])(?<!\d[ ._\u00a0\u2013-])\d(?:[ ._\u00a0\u2013-]?\d){14,18}(?![ ._\u00a0\u2013-]?\d)")


def carta(testo: str) -> bool:
    """True se nel testo c'è il numero di una carta, cioè cifre che passano il controllo di Luhn."""
    for m in _CARTA.finditer(testo):
        cifre = re.sub(r"\D", "", m.group())
        if sum(int(c) if i % 2 == 0 else sum(divmod(int(c) * 2, 10)) for i, c in enumerate(reversed(cifre))) % 10 == 0:
            return True
    return False


def perche_no(testo: str, nome: str = "") -> str:
    """Il motivo per cui un testo non si scrive in una scheda della memoria, o "". Con `nome` il testo è il valore di
    quel dato: si guardano insieme, perché da solo "Gatto2026!" non dice di essere una password (2/1/2027)."""
    if nome and NOME_SEGRETO.search(nome):
        return f"{nome}: è un segreto, e qui non si tiene"
    if carta(testo):
        return f"{nome or 'il testo'}: sembra il numero di una carta, e qui non si tiene"
    intero = f"{nome}: {testo}" if nome else testo
    if togli(intero)[0] != intero:
        return f"{nome or 'il testo'}: sembra contenere una password o una chiave, e qui non si tiene"
    return ""
