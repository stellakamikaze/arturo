#!/usr/bin/env python3
"""IN01-IN03: un solo suono quando una sessione aspetta (hooks/input-notifier-start.sh, 4/12/2026).

Dentro Volta a ogni permesso suonavano due suoni: Sosumi di Arturo e l'avviso di Volta. Ora dentro Volta
(HC_TERMINAL_ID) suona solo Volta. ARTURO_SUONO_CMD sostituisce afplay nel banco.

IN01 fuori da Volta su macOS lo hook suona Sosumi.
IN02 dentro Volta lo hook non suona.
IN03 dentro Volta con ARTURO_SUONO_VOLTA=1 lo hook suona.
"""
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


@unittest.skipUnless(sys.platform == "darwin", "il suono con afplay c'è solo su macOS")
class TestInputNotifier(unittest.TestCase):
    def lancia(self, extra, attesa=5.0):
        with tempfile.TemporaryDirectory() as d:
            segno = Path(d) / "suonato"
            finto = Path(d) / "afplay"
            finto.write_text(f'#!/bin/sh\necho "$1" > "{segno}"\n')
            finto.chmod(0o755)
            env = {k: v for k, v in os.environ.items() if k not in ("HC_TERMINAL_ID", "ARTURO_SUONO_VOLTA")}
            env.update(extra)
            env["ARTURO_SUONO_CMD"] = str(finto)
            r = subprocess.run(["bash", str(HOOK)], input="{}", text=True, env=env, timeout=10)
            self.assertEqual(r.returncode, 0)
            # afplay parte staccato: sotto carico arriva dopo (un rosso dopo il gate, 5/12/2026).
            for _ in range(int(attesa / 0.02)):
                if segno.exists():
                    break
                time.sleep(0.02)
            return segno.read_text().strip() if segno.exists() else None

    def test_in01_fuori_da_volta_suona(self):
        self.assertTrue(self.lancia({}).endswith("Sosumi.aiff"))

    def test_in02_dentro_volta_tace(self):
        self.assertIsNone(self.lancia({"HC_TERMINAL_ID": "t1"}, attesa=1.0))

    def test_in03_dentro_volta_con_interruttore_suona(self):
        self.assertTrue(self.lancia({"HC_TERMINAL_ID": "t1", "ARTURO_SUONO_VOLTA": "1"}).endswith("Sosumi.aiff"))


if __name__ == "__main__":
    unittest.main()
