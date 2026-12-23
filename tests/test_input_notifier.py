#!/usr/bin/env python3
"""IN01-IN08: suono e notifica quando una sessione aspetta (hooks/input-notifier-start.sh, 4/12/2026 e 7/12/2026).

Dentro Volta a ogni permesso suonavano due suoni: Sosumi di Arturo e l'avviso di Volta. Ora dentro Volta
(HC_TERMINAL_ID) suona solo Volta. Dal 7/12/2026 (#7113) fuori da Volta parte anche una notifica di sistema col nome
del progetto nel titolo. ARTURO_SUONO_CMD e ARTURO_NOTIFICA_CMD sostituiscono afplay e osascript nel banco.

IN01 fuori da Volta su macOS lo hook suona Sosumi.
IN02 dentro Volta lo hook non suona e non notifica.
IN03 dentro Volta con ARTURO_SUONO_VOLTA=1 lo hook suona.
IN04 un permesso: titolo "Arturo · <cartella>", testo "Aspetta un tuo permesso".
IN05 da un worktree di Arturo il titolo porta il progetto, non il nome del worktree; idle_prompt ha il suo testo.
IN06 un apice nel nome della cartella arriva intero come argomento, fuori dallo script AppleScript.
IN07 ARTURO_NOTIFICA=0 spegne la notifica e lascia il suono.
IN08 un json.py nella cartella della sessione non parte (revisione di sicurezza del 23/12/2026, E2), e la notifica esce.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

# Il gate lancia ogni banco con --repo <copia>: lo hook si prende da lì.
RADICE = Path(__file__).resolve().parent.parent
if "--repo" in sys.argv:
    i = sys.argv.index("--repo")
    RADICE = Path(sys.argv[i + 1]).resolve()
    del sys.argv[i:i + 2]
HOOK = RADICE / "hooks" / "input-notifier-start.sh"


def aspetta(segno, attesa):
    # afplay e osascript partono staccati: sotto carico arrivano dopo (un rosso dopo il gate, 5/12/2026).
    for _ in range(int(attesa / 0.02)):
        if segno.exists() and segno.read_text().endswith("\n"):
            break
        time.sleep(0.02)
    return segno.read_text() if segno.exists() else None


@unittest.skipUnless(sys.platform == "darwin", "il suono con afplay e la notifica con osascript ci sono solo su macOS")
class TestInputNotifier(unittest.TestCase):
    def lancia(self, extra, dati=None, attesa=5.0, attesa_notifica=None, cwd=None):
        with tempfile.TemporaryDirectory() as d:
            suono, notifica = Path(d) / "suonato", Path(d) / "notificato"
            finto_suono, finto_notifica = Path(d) / "afplay", Path(d) / "osascript"
            finto_suono.write_text(f'#!/bin/sh\necho "$1" > "{suono}"\n')
            # Gli ultimi due argomenti sono titolo e testo; uno per riga, chiusi da una riga vuota.
            finto_notifica.write_text(
                f'#!/bin/bash\n{{ for a in "$@"; do printf "%s\\n" "$a"; done; }} > "{notifica}.tmp"; mv "{notifica}.tmp" "{notifica}"\n')
            finto_suono.chmod(0o755)
            finto_notifica.chmod(0o755)
            env = {k: v for k, v in os.environ.items()
                   if k not in ("HC_TERMINAL_ID", "ARTURO_SUONO_VOLTA", "ARTURO_NOTIFICA")}
            env.update(extra)
            env["ARTURO_SUONO_CMD"] = str(finto_suono)
            env["ARTURO_NOTIFICA_CMD"] = str(finto_notifica)
            r = subprocess.run(["bash", str(HOOK)], input=json.dumps(dati or {}), text=True, env=env, timeout=10, cwd=cwd)
            self.assertEqual(r.returncode, 0)
            s = aspetta(suono, attesa)
            n = aspetta(notifica, attesa if attesa_notifica is None else attesa_notifica)
            return (s.strip() if s else None), (n.splitlines()[-2:] if n else None)

    def test_in01_fuori_da_volta_suona(self):
        self.assertTrue(self.lancia({})[0].endswith("Sosumi.aiff"))

    def test_in02_dentro_volta_tace(self):
        self.assertEqual(self.lancia({"HC_TERMINAL_ID": "t1"}, attesa=1.0), (None, None))

    def test_in03_dentro_volta_con_interruttore_suona(self):
        self.assertTrue(self.lancia({"HC_TERMINAL_ID": "t1", "ARTURO_SUONO_VOLTA": "1"})[0].endswith("Sosumi.aiff"))

    def test_in04_permesso_col_nome_del_progetto(self):
        _, n = self.lancia({}, {"notification_type": "permission_prompt", "cwd": "/Users/x/Documents/ClaudeCode/libro"})
        self.assertEqual(n, ["Arturo · libro", "Aspetta un tuo permesso"])

    def test_in05_worktree_porta_il_progetto(self):
        _, n = self.lancia({}, {"notification_type": "idle_prompt",
                                "cwd": "/Users/x/Documents/ClaudeCode/arturo/.claude/worktrees/arturo-20261207-0840"})
        self.assertEqual(n, ["Arturo · arturo", "Ha finito e aspetta una tua risposta"])

    def test_in06_apice_nel_nome(self):
        _, n = self.lancia({}, {"notification_type": "agent_needs_input", "cwd": "/tmp/l'altro \"progetto\""})
        self.assertEqual(n, ["Arturo · l'altro \"progetto\"", "Aspetta una tua risposta"])

    def test_in07_interruttore_spegne_la_notifica(self):
        s, n = self.lancia({"ARTURO_NOTIFICA": "0"}, {"notification_type": "permission_prompt", "cwd": "/tmp/p"},
                           attesa_notifica=1.0)
        self.assertTrue(s.endswith("Sosumi.aiff"))
        self.assertIsNone(n)

    def test_in08_modulo_nella_cartella_del_progetto(self):
        with tempfile.TemporaryDirectory() as d:
            segno = Path(d) / "partito"
            (Path(d) / "json.py").write_text(f"open({str(segno)!r}, 'w').close()\nraise ImportError\n")
            _, n = self.lancia({}, {"notification_type": "idle_prompt", "cwd": "/tmp/perché"}, cwd=d)
            self.assertFalse(segno.exists(), "IN08 la notifica esegue il json.py della cartella del progetto")
            self.assertEqual(n, ["Arturo · perché", "Ha finito e aspetta una tua risposta"])


if __name__ == "__main__":
    unittest.main()
