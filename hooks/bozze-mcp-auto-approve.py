#!/usr/bin/env python3
"""PreToolUse (mcp__.*draft.*): una BOZZA creata via MCP non chiede conferma, un invio si'.

L'ask di settings.json `mcp__*__*send*` ferma anche `slack_send_message_draft`, che
crea solo una bozza: il flusso draft-first vuole che la bozza non chieda mai, perché
è il passo in cui la persona legge il testo prima di decidere. Questo hook approva
gli strumenti MCP di qualunque collegamento che preparano una bozza (`create_draft`,
`*_draft`, `update_draft`) e tace su tutto il resto: l'invio di una bozza
(`send_draft`, `drafts_send`), la pubblicazione, la cancellazione e l'inoltro restano
soggetti alle regole di settings.json.

Fail-open: un input che non si legge non riceve nessuna decisione.
"""
import json
import re
import sys

# Lo strumento deve FINIRE con draft/drafts: la bozza è il risultato. La parola
# subito prima dice cosa fa: `create_draft`, `update_draft`, `slack_send_message_draft`
# preparano; `send_draft`, `publish_draft`, `delete_draft` agiscono. Un nome che non
# finisce con draft (`create_draft_and_send`, `drafts_send`) non riceve l'allow.
# Dal 23/12/2026 (rilievo GU-09) l'elenco dice chi passa, non chi resta fuori: `approve_draft`, `release_draft` e
# ogni verbo che nessuno ha previsto passavano senza conferma. Un verbo che agisce in un punto qualunque del nome
# ferma l'allow, salvo `send_message_draft`, il nome con cui Slack prepara una bozza.
_FINALE = re.compile(r"(?:^|[_-])([a-z0-9]+)[_-](?:(?:all|the|my)[_-])?drafts?$")
_PREPARA = frozenset("create update save edit new add write compose prepare make get list read".split())
_AGISCE = frozenset("send publish schedule delete trash remove share forward post submit dispatch approve release "
                    "finalize execute apply launch empty purge discard clear merge deploy".split())
# Le parole che possono stare fra il verbo e draft: dicono di cosa è la bozza.
_COSA = frozenset("slack gmail outlook email mail message messages reply thread canvas post doc document note".split())
_SLACK = re.compile(r"(?:^|[_-])send[_-]message[_-]draft$")


def e_bozza(nome_tool: str) -> bool:
    if not nome_tool.startswith("mcp__"):
        return False
    strumento = nome_tool.split("__", 2)[-1].lower()
    if _SLACK.search(strumento):
        return True
    m = _FINALE.search(strumento)
    if not m or (m.group(1) not in _PREPARA and m.group(1) not in _COSA):
        return False
    parole = set(re.split(r"[_-]", strumento))
    return bool(parole & _PREPARA) and not parole & (_AGISCE - _COSA)


def main() -> int:
    try:
        dati = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except Exception:
        return 0
    nome = dati.get("tool_name") or ""
    if isinstance(nome, str) and e_bozza(nome):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": "Bozza via MCP (nessun invio): approvata senza conferma.",
        }}))
    return 0


if __name__ == "__main__":
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
