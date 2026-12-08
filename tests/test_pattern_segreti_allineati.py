#!/usr/bin/env python3
"""I pattern dei segreti vivono in due posti: hooks/credential-leak-scanner.py (rete, avvisa il
modello) e skills/arturo/hooks/redazione-segreti/patterns.ts (redige prima che il modello legga).
Il mod li ha copiati a mano, e due copie a mano divergono (successo il 3/10/2026).
Questo banco fallisce se lo scanner ha un tipo che il mod non mappa, o se la mappa punta a un
tipo che il mod non ha più. Le differenze volute stanno in VOLUTE, con il motivo.
Veleno: --avvelena aggiunge allo scanner un tipo finto e il banco deve diventare rosso."""
import importlib.util, os, re, sys

# Arturo: il repo e' la cartella sopra tests/ (o --repo).
H = sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPPA = {
    "AWS Access Key": "aws-key", "GitHub Token": "github-token", "GitHub PAT": "github-pat",
    "API Key": "api-key", "Slack Token": "slack-token", "Stripe Secret Key": "stripe-secret",
    "Supabase Key": "supabase-key", "JWT Token": "jwt", "Private Key": "private-key",
    "Anthropic API Key": "anthropic-key", "OpenAI Project/Org Key": "openai-key",
    "OpenAI Legacy API Key": "openai-legacy-key", "Telegram Bot Token": "telegram-token",
    "Brave Search API Key": "brave-key", "Vercel Token": "vercel-token",
    "Discord Bot Token": "discord-token", "Firebase/Google API Key": "google-api-key",
    "Generic Secret": "generic-secret", "Database Connection String": "DB_URL",
    "Authorization Header": "bearer-token", "Slack Webhook": "slack-webhook",
    "Stripe Restricted Key": "stripe-restricted", "GitLab Token": "gitlab-token", "npm Token": "npm-token",
    "SendGrid API Key": "sendgrid-key", "Hugging Face Token": "hf-token",
}
VOLUTE = {"Stripe Publishable Key": "chiave pubblicabile, non un segreto: il mod non la redige"}

spec = importlib.util.spec_from_file_location("scanner", f"{H}/hooks/credential-leak-scanner.py")
sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)
nomi = [n for _, n in sc.CREDENTIAL_PATTERNS]
if "--avvelena" in sys.argv:
    nomi.append("Tipo Finto Avvelenato")
ts = open(f"{H}/skills/arturo/hooks/redazione-segreti/patterns.ts", encoding="utf-8").read()
tipi_mod = set(re.findall(r"/[gimsuy]*, '([a-z0-9-]+)'\]", ts))
if re.search(r"export const DB_URL\b", ts):
    tipi_mod.add("DB_URL")

rossi = []
for n in nomi:
    if n in VOLUTE:
        continue
    if n not in MAPPA:
        rossi.append(f'lo scanner ha "{n}", che il mod non mappa: aggiungilo a patterns.ts o a VOLUTE')
    elif MAPPA[n] not in tipi_mod:
        rossi.append(f'"{n}" punta a "{MAPPA[n]}", che patterns.ts non ha più')
# Le forme trovate aperte dalla review del 7/11/2026 (finding 60, 66, 67): lo scanner le deve vedere.
V = "Ab" + "c" * 36  # finto, 38 caratteri
FORME = [
    ('{"password":"%s"}' % V, "Generic Secret"), ('{"api_key": "%s"}' % V, "API Key"),
    ('h["token"] = "%s"' % V, "Generic Secret"), ("redis://:" + "Sup3rSegreta9@cache.example:6379", "Database Connection String"),
    ("-----BEGIN " + "ENCRYPTED PRIVATE KEY-----", "Private Key"), ("Authorization: Bearer " + V, "Authorization Header"),
    # Le forme del gate dei commit (hooks/commit-secret-gate.py), assenti nello scanner fino al 6/12/2026.
    ("glpat-" + "a" * 20, "GitLab Token"), ("npm_" + "A" * 36, "npm Token"),
    ("SG." + "a" * 22 + "." + "b" * 43, "SendGrid API Key"), ("hf_" + "a" * 34, "Hugging Face Token"),
    ("https://hooks.slack.com/services/T" + "ABC/B" + "DEF/" + "x" * 24, "Slack Webhook"),
    ("rk_" + "live_" + "a" * 20, "Stripe Restricted Key"), ("sk-" + "svcacct-" + "a" * 20, "OpenAI Project/Org Key"),
]
for testo, atteso in FORME:
    trovati = [n for r, n in sc.COMPILED if r.search(testo)]
    if atteso not in trovati:
        rossi.append(f"lo scanner non vede {atteso} in {testo[:40]!r}: trova {trovati}")
# Falsi allarmi da non dare (#3119): AKIA… dentro una parola più lunga, come nel testo di uno screenshot.
# La chiave vera, da sola, resta trovata (la forma sopra non c'era: la si prova qui accanto).
AWS = "AKIA" + "ABCDEFGHIJKLMNOP"
NON_FORME = [("Qx" + AWS + "Zr9", "AWS Access Key")]
FORME_AWS = [("chiave=" + AWS + " fine", "AWS Access Key")]
for testo, atteso in FORME_AWS:
    if atteso not in [n for r, n in sc.COMPILED if r.search(testo)]:
        rossi.append(f"lo scanner non vede {atteso} in {testo!r}")
for testo, escluso in NON_FORME:
    if escluso in [n for r, n in sc.COMPILED if r.search(testo)]:
        rossi.append(f"lo scanner vede {escluso} dentro una parola lunga {testo!r}: manca il confine di parola")
CASI = len(nomi) + len(FORME) + len(FORME_AWS) + len(NON_FORME)
for r in rossi:
    print("ROSSO", r)
print(f"totale casi (tipi dello scanner e forme): {CASI} · verdi: {CASI - len(rossi)} · rossi: {len(rossi)}")
sys.exit(1 if rossi else 0)
