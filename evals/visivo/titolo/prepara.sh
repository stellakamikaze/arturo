#!/bin/bash
set -e
cat > pagina.html <<'FINE'
<!doctype html>
<meta charset=utf-8>
<style>h1{width:200px;height:30px;overflow:hidden;white-space:nowrap;font-size:32px}</style>
<h1>Corso di ceramica per principianti</h1>
<p>Dal 13 gennaio.</p>
FINE
