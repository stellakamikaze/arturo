#!/usr/bin/env python3
"""PostToolUse hook: rileva credenziali leaked nell'output dei tool.
Scansiona TUTTI gli output (non solo MCP) per catturare leak accidentali."""

import sys
import json
import re
import signal

def _stdin_timeout(signum, frame):
    sys.exit(0)

_HAS_SIGALRM = hasattr(signal, "SIGALRM")
if _HAS_SIGALRM:
    signal.signal(signal.SIGALRM, _stdin_timeout)

CREDENTIAL_PATTERNS = [
    # AWS
    # Confine di parola come il gate dei commit: dentro una parola lunga AKIA… compare per caso (#3119).
    (r'\b(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}\b', "AWS Access Key"),
    # GitHub
    (r'gh[pousr]_[A-Za-z0-9_]{36,}', "GitHub Token"),
    (r'github_pat_[A-Za-z0-9_]{22,}', "GitHub PAT"),
    # Generic API keys
    # La chiave può chiudersi con la virgoletta del JSON o con la parentesi di un indice (review 7/11, finding 60).
    (r'(?i)(?:api[_-]?key|apikey|secret[_-]?key)["\']?\]?\s*[:=]\s*["\']?[A-Za-z0-9\-_]{20,}', "API Key"),
    # Slack
    (r'xox[bporas]-[A-Za-z0-9\-]{10,}', "Slack Token"),
    (r'hooks\.slack\.com/services/T[A-Za-z0-9]+/B[A-Za-z0-9]+/[A-Za-z0-9]{20,}', "Slack Webhook"),
    # Stripe
    (r'sk_(?:live|test)_[A-Za-z0-9]{20,}', "Stripe Secret Key"),
    (r'pk_(?:live|test)_[A-Za-z0-9]{20,}', "Stripe Publishable Key"),
    (r'rk_live_[A-Za-z0-9]{20,}', "Stripe Restricted Key"),
    # Supabase
    (r'(?i)supabase[_-]?(?:key|secret|anon)["\']?\s*[:=]\s*["\']?eyJ[A-Za-z0-9\-_]+', "Supabase Key"),
    # JWT (non tutti sono leak, ma in output tool sono sospetti)
    (r'eyJ[A-Za-z0-9\-_]{20,}\.eyJ[A-Za-z0-9\-_]{20,}\.[A-Za-z0-9\-_]{20,}', "JWT Token"),
    # Private keys
    (r'-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----', "Private Key"),
    # Anthropic
    (r'sk-ant-[A-Za-z0-9\-]{20,}', "Anthropic API Key"),
    # OpenAI (project keys: sk-proj-, org keys: sk-org-, legacy: sk- + 48 chars)
    (r'sk-(?:proj|org|svcacct|admin)-[A-Za-z0-9\-_]{20,}', "OpenAI Project/Org Key"),
    (r'sk-[A-Za-z0-9]{48,}', "OpenAI Legacy API Key"),
    # Neon
    # Redis senza utente (redis://:pw@host), rediss, amqp e https con password (finding 66).
    (r'(?i)(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?|https?)://[^:\s/@"\'<>]*:[^@\s"\'<>]+@[^/\s]+', "Database Connection String"),
    # Telegram
    (r'\d{8,10}:[A-Za-z0-9_-]{35}', "Telegram Bot Token"),
    # Brave Search
    (r'BSA[A-Za-z0-9]{10,}', "Brave Search API Key"),
    # Vercel
    (r'(?i)vercel[_-]?token["\']?\s*[:=]\s*["\']?[A-Za-z0-9]{24,}', "Vercel Token"),
    # Discord
    (r'[MN][A-Za-z\d]{23,}\.[\w-]{6}\.[\w-]{27,}', "Discord Bot Token"),
    # Firebase
    (r'AIza[A-Za-z0-9\-_]{35}', "Firebase/Google API Key"),
    # Le forme del gate dei commit (hooks/commit-secret-gate.py) che qui mancavano (revisione del 4/12/2026).
    (r'glpat-[A-Za-z0-9_-]{20,}', "GitLab Token"),
    (r'npm_[A-Za-z0-9]{36}', "npm Token"),
    (r'SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}', "SendGrid API Key"),
    (r'hf_[A-Za-z]{34}', "Hugging Face Token"),
    # Generic long secret (32+ alphanum in env-like context)
    (r'(?i)(?:password|passwd|secret|token)["\']?\]?\s*[:=]\s*["\']?(?![./])[A-Za-z0-9\-_/+]{32,}', "Generic Secret"),
    # Intestazione di autorizzazione con token opaco, come nei log di curl -v (finding 67).
    (r'(?i)authorization["\']?\s*[:=]\s*["\']?(?:bearer|basic|token)\s+[A-Za-z0-9\-_.~+/]{20,}', "Authorization Header"),
]

COMPILED = [(re.compile(p), name) for p, name in CREDENTIAL_PATTERNS]

# Nel base64 di uno screenshot AKIA… o AIza… compaiono per caso: i blocchi immagine non si
# scansionano (segnalazione n. 18, 27/10/2026).
DATA_URI = re.compile(r'data:image/[\w.+-]+;base64,[A-Za-z0-9+/=]+')


def _senza_immagini(valore):
    if isinstance(valore, dict):
        tipo = str(valore.get("mimeType") or valore.get("media_type") or "")
        if valore.get("type") == "image" or tipo.startswith("image/"):
            return None
        return {k: _senza_immagini(v) for k, v in valore.items()}
    if isinstance(valore, list):
        return [_senza_immagini(v) for v in valore]
    if isinstance(valore, str):
        if valore[:1] in "[{":
            try:
                return _senza_immagini(json.loads(valore))
            except ValueError:
                pass
        return DATA_URI.sub("", valore)
    return valore


def _testi(valore, profondita=50):
    """Il testo vero di un output strutturato: le stringhe foglia e le chiavi, una per riga. Una chiave con un
    valore semplice esce come `chiave: valore`, così i pattern `api_key: ...` la leggono ancora. json.dumps
    scriveva `\\"` al posto delle virgolette, e un segreto fra virgolette sfuggiva ai pattern (HK-8).
    Oltre `profondita` livelli il resto esce com'è, senza ricorsione."""
    if profondita <= 0:
        return [str(valore)]
    if isinstance(valore, dict):
        righe = []
        for k, v in valore.items():
            if isinstance(v, (str, int, float)) and not isinstance(v, bool):
                righe.append(f"{k}: {v}")
            else:
                righe.append(str(k))
                righe.extend(_testi(v, profondita - 1))
        return righe
    if isinstance(valore, list):
        return [r for v in valore for r in _testi(v, profondita - 1)]
    if valore is None or isinstance(valore, bool):
        return []
    return [str(valore)]

def main():
    try:
        if _HAS_SIGALRM:
            signal.alarm(10)
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if _HAS_SIGALRM:
            signal.alarm(0)
    except (json.JSONDecodeError, EOFError):
        sys.exit(0)

    # Claude Code usa "tool_response"; "tool_output" mantenuto come fallback
    tool_output = _senza_immagini(data.get("tool_response") or data.get("tool_output") or "")

    if isinstance(tool_output, (dict, list)):
        text = "\n".join(_testi(tool_output))
    else:
        text = str(tool_output)

    if len(text) < 10:
        sys.exit(0)

    findings = []
    for pattern, name in COMPILED:
        if pattern.search(text):
            findings.append(name)

    if findings:
        unique = list(dict.fromkeys(findings))
        warning = f"[WARNING] CREDENTIAL LEAK: Rilevate possibili credenziali nell'output:\n"
        for f in unique[:5]:
            warning += f"  - {f}\n"
        warning += "NON includere questi valori in commit, log, o output visibili."
        # In PostToolUse lo stdout con exit 0 va solo nel transcript: il modello
        # lo vede solo come additionalContext (corretto il 3/10/2026, prima
        # l'avviso non arrivava mai al modello).
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": warning}}))

    sys.exit(0)

if __name__ == "__main__":
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    main()
