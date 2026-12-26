#!/usr/bin/env python3
"""AP01-AP03: "riprendiamo" al primo messaggio fa aprire /inizio (#7643). A metà lavoro, o su un testo, no."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent


def avviso(frase, righe=""):
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "t.jsonl"
        t.write_text(righe, encoding="utf-8")
        r = subprocess.run([sys.executable, str(RADICE / "hooks" / "inject-now.py")], capture_output=True, text=True, encoding="utf-8",
                           input=json.dumps({"prompt": frase, "transcript_path": str(t), "session_id": "ap", "cwd": d}), timeout=60)
        return "APERTURA:" in r.stdout


def main():
    rossi = 0
    casi = [("AP01", f, "", True) for f in ("riprendiamo", "Da dove ripartiamo?", "continuiamo col festival", "dove eravamo rimasti?")]
    casi += [("AP02", "riprendiamo", '{"type":"assistant"}\n', False)]
    casi += [("AP03", f, "", False) for f in ("riprendiamo la frase 'il mare' e accorciala", "scrivi una lista", "/inizio festival")]
    for nome, frase, righe, atteso in casi:
        ok = avviso(frase, righe) is atteso
        rossi += not ok
        print("PASS" if ok else "FAIL", nome, frase)
    print(f"test_apertura_parole: {len(casi)} casi, {rossi} rossi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
