# gate-lucchetto.sh: un solo gate completo per macchina (#4360).
#
# Due tests/verifica-allineamento.sh in parallelo sulla stessa macchina si pestano: il 30-31/10/2026
# sul MacBook Air hanno dato rossi (T22 di test_todo, SM04 di test_schede_mac) che da soli passano.
# Il gate prende il lucchetto all'avvio. Il secondo aspetta in fila e dice chi lo tiene.
#
# Il lucchetto è una cartella: mkdir è atomico su macOS, Linux e Windows (Git Bash). Dentro, il file
# "chi" dice pid, ora di partenza e repository del gate che lo tiene. Un lucchetto il cui pid non
# gira più (gate ucciso con kill -9, Mac spento) si toglie da solo al primo gate che lo trova.
#
# La fila (5/12/2026): chi aspetta prende un biglietto numerato nella cartella "<lucchetto>.fila", e solo
# il primo biglietto vivo prova a prendere il lucchetto o a togliere quello morto. Prima tutti riprovavano
# ogni ARTURO_GATE_PASSO secondi, e un gate arrivato dopo poteva passare avanti a uno che aspettava da
# un'ora. Il biglietto è un file creato con noclobber, quindi due gate non hanno mai lo stesso numero.
# Un biglietto col pid di un gate che non gira più si toglie.
#
# Uso (dentro uno script bash):
#   source bin/gate-lucchetto.sh
#   gate_lucchetto_prendi "$percorso" "descrizione di chi lo prende" || exit 1
#   trap gate_lucchetto_lascia EXIT
#
# ARTURO_GATE_ATTESA: secondi massimi di attesa (predefinito 5400, un'ora e mezza: un gate completo
# dura fra 20 e 50 minuti). Scaduti, il gate esce rosso e dice chi tiene il lucchetto.
# ARTURO_GATE_PASSO: secondi fra un controllo e l'altro (predefinito 15).

GATE_LUCCHETTO_DIR=""
GATE_LUCCHETTO_BIGLIETTO=""

# Un biglietto nuovo in fondo alla fila: il numero dopo il più alto. Stampa il percorso.
# Tetto di 200 tentativi, circa 10 secondi: se la fila non si può creare (un file al suo posto, una cartella
# senza permessi) il gate esce rosso col motivo. Prima girava all'infinito in silenzio (revisione del 4/12/2026).
_gate_lucchetto_biglietto() {
  local fila="$1" n tentativi=0
  while (( tentativi < 200 )); do
    tentativi=$(( tentativi + 1 ))
    mkdir -p "$fila" 2>/dev/null
    n=$(ls "$fila" 2>/dev/null | grep -E '^[0-9]+$' | sort -n | tail -1)
    n=$(( ${n:-0} + 1 ))
    if ( set -C; printf '%s\n' "$$" > "$fila/$n" ) 2>/dev/null; then
      printf '%s\n' "$fila/$n"
      return 0
    fi
    sleep 0.05
  done
  echo "FAIL: non riesco a prendere un biglietto nella fila $fila: controlla che sia una cartella scrivibile" >&2
  return 1
}

# Il primo biglietto vivo della fila. I biglietti dei gate che non girano più si tolgono.
_gate_lucchetto_primo() {
  local fila="$1" b p
  for b in $(ls "$fila" 2>/dev/null | grep -E '^[0-9]+$' | sort -n); do
    p=$(cat "$fila/$b" 2>/dev/null || true)
    if [[ "$p" =~ ^[0-9]+$ ]] && ! kill -0 "$p" 2>/dev/null; then
      rm -f "$fila/$b"
      continue
    fi
    printf '%s\n' "$fila/$b"
    return 0
  done
}

_gate_lucchetto_esci_dalla_fila() {
  [[ -n "$GATE_LUCCHETTO_BIGLIETTO" ]] || return 0
  rm -f "$GATE_LUCCHETTO_BIGLIETTO"
  rmdir "$(dirname "$GATE_LUCCHETTO_BIGLIETTO")" 2>/dev/null || true
  GATE_LUCCHETTO_BIGLIETTO=""
}

# Toglie un lucchetto rimasto, solo se è ancora quello letto come morto (1/11/2026, F02 F03).
# La cartella si rinomina prima su un nome solo suo (mv è atomico): se dentro c'è ora un "chi" diverso,
# è il lucchetto vivo di un altro gate e torna al suo posto. Niente rm -rf: si toglie solo "chi" e poi la
# cartella vuota. Una cartella con altri file non è un lucchetto, e il gate esce rosso senza toccarla.
_gate_lucchetto_togli() {
  local dir="$1" letto="$2" morto="$1.morto.$$" ora
  if [[ -n "$(ls -A "$dir" 2>/dev/null | grep -vx chi)" ]]; then
    echo "FAIL: $dir contiene altri file: non è un lucchetto del gate. Controlla ARTURO_GATE_LUCCHETTO." >&2
    return 1
  fi
  mv "$dir" "$morto" 2>/dev/null || return 0   # già tolto o preso da un altro: si riprova il giro
  ora=$(cat "$morto/chi" 2>/dev/null || true)
  if [[ "$ora" != "$letto" ]]; then
    mv "$morto" "$dir" 2>/dev/null || echo "LUCCHETTO: il lucchetto di un altro gate è rimasto in $morto" >&2
    return 0
  fi
  rm -f "$morto/chi"
  rmdir "$morto" 2>/dev/null || { echo "FAIL: $morto non si toglie: contiene altri file" >&2; return 1; }
  return 0
}

gate_lucchetto_prendi() {
  local dir="$1" descrizione="${2:-}" attesa="${ARTURO_GATE_ATTESA:-5400}" passo="${ARTURO_GATE_PASSO:-15}"
  local inizio=$SECONDS detto="" chi pid primo
  mkdir -p "$(dirname "$dir")"
  GATE_LUCCHETTO_BIGLIETTO=$(_gate_lucchetto_biglietto "$dir.fila") || return 1
  while :; do
    # Il biglietto tolto da un altro (un numero riusato dopo un gate morto): si torna in fondo alla fila.
    if [[ ! -f "$GATE_LUCCHETTO_BIGLIETTO" ]]; then
      GATE_LUCCHETTO_BIGLIETTO=$(_gate_lucchetto_biglietto "$dir.fila") || return 1
    fi
    primo=$(_gate_lucchetto_primo "$dir.fila")
    if [[ "$primo" == "$GATE_LUCCHETTO_BIGLIETTO" ]] && mkdir "$dir" 2>/dev/null; then
      break
    fi
    chi=$(cat "$dir/chi" 2>/dev/null || true)
    pid=${chi%%,*}
    if [[ "$primo" != "$GATE_LUCCHETTO_BIGLIETTO" ]]; then
      :  # non è il suo turno: aspetta senza toccare il lucchetto
    elif [[ "$pid" =~ ^[0-9]+$ ]] && ! kill -0 "$pid" 2>/dev/null; then
      echo "LUCCHETTO: il gate che lo teneva non gira più ($chi): tolgo il lucchetto rimasto" >&2
      _gate_lucchetto_togli "$dir" "$chi" || { _gate_lucchetto_esci_dalla_fila; return 1; }
      continue
    elif [[ -z "$chi" ]] && [[ -n "$(find "$dir" -maxdepth 0 -mmin +1 2>/dev/null)" ]]; then
      # Una cartella senza "chi" da oltre un minuto: un gate morto fra mkdir e la scrittura.
      echo "LUCCHETTO: lucchetto senza proprietario da oltre un minuto: lo tolgo" >&2
      _gate_lucchetto_togli "$dir" "" || { _gate_lucchetto_esci_dalla_fila; return 1; }
      continue
    fi
    if [[ -n "$chi" && "$chi" != "$detto" ]]; then
      echo "LUCCHETTO: un altro gate completo gira su questa macchina (pid ${chi}). Aspetto che finisca." >&2
      detto=$chi
    fi
    if (( SECONDS - inizio >= attesa )); then
      echo "FAIL: dopo ${attesa}s il lucchetto del gate è ancora preso (pid ${chi:-sconosciuto}). Se quel gate è fermo, toglilo: rm -f $dir/chi; rmdir $dir" >&2
      _gate_lucchetto_esci_dalla_fila
      return 1
    fi
    sleep "$passo"
  done
  printf '%s, dalle %s, %s\n' "$$" "$(date +%H:%M:%S)" "$descrizione" > "$dir/chi"
  GATE_LUCCHETTO_DIR=$dir
  _gate_lucchetto_esci_dalla_fila
  [[ -z "$detto" ]] || echo "LUCCHETTO: preso dopo $(( SECONDS - inizio ))s di attesa" >&2
  return 0
}

gate_lucchetto_lascia() {
  # Toglie il lucchetto solo se è ancora suo: mai quello di un altro gate.
  local dir="$GATE_LUCCHETTO_DIR" chi
  [[ -n "$dir" ]] || return 0
  chi=$(cat "$dir/chi" 2>/dev/null || true)
  if [[ "${chi%%,*}" == "$$" ]]; then
    rm -f "$dir/chi"
    rmdir "$dir" 2>/dev/null || true
  fi
  GATE_LUCCHETTO_DIR=""
  return 0
}
