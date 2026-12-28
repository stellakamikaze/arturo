# I file e i comandi

Testo separato da punto e virgola, un importo come `1.850,00`, una data come `15/01/2027`. Una casella che non si sa resta vuota.
Un testo che contiene un punto e virgola va fra virgolette. I nomi delle colonne sono questi, l'ordine è libero, e una colonna
in più non dà fastidio. Nessuna riga di totale in `spese.csv` e in `entrate.csv`.

## `budget.csv`

```csv
Voce;Previsto senza IVA
Palco e luci;4.000,00
Musicisti;3.000,00
Imprevisti;700,00
Totale;7.700,00
```

La seconda colonna si chiama `Previsto senza IVA` oppure `Previsto con IVA`: è quel nome a decidere su quale base si confronta tutto.

## `spese.csv`

```csv
Data;Fornitore;Che cosa;Voce;Tipo;Numero;Imponibile;IVA;Totale;Trattenute;Scadenza;Pagato il;Pagato;File;Prova
04/01/2027;Luci Srl;Acconto noleggio;Palco e luci;fattura;12/2027;1.000,00;220,00;1.220,00;;31/01/2027;20/01/2027;;documenti/luci-12.xml;documenti/bonifico-luci.pdf
;Luci Srl;Saldo da contratto;Palco e luci;impegno;;2.500,00;550,00;3.050,00;;;;;documenti/contratto-luci.pdf;
```

- **Voce**: una di quelle del budget, scritta uguale.
- **Tipo**: `fattura`, `ricevuta`, `scontrino`, `nota di credito` (con gli importi negativi), oppure `impegno` per un accordo preso e
  non ancora fatturato. Quando arriva la fattura, l'impegno si toglie; se copre solo una parte, si abbassa a ciò che manca. Di un
  accordo a voce si sa spesso solo il totale: basta quello, se il budget è con IVA. Se il budget è senza IVA serve l'imponibile, e lo
  si chiede.
- **Trattenute**: ciò che è nel totale ma non va al fornitore, come la ritenuta d'acconto.
- **Pagato**: solo se è stata pagata una parte. Con la data e senza la cifra vuol dire pagata tutta. Se la
  persona sa che è pagata ma non quando, in `Pagato il` va `sì`: la data resta da trovare.
- **File** e **Prova**: il documento della spesa e quello del pagamento, col percorso che parte da questa cartella.

## `entrate.csv`

```csv
Data;Da;Che cosa;Tipo;Numero;Imponibile;IVA;Totale;Trattenute;Scadenza;Incassato il;Incassato;File
10/01/2027;Comune;Contributo, prima parte;ricevuta;;5.000,00;0;5.000,00;;;10/01/2027;;documenti/contributo.pdf
```

Un'entrata promessa e non ancora fatturata ha come tipo `impegno`.

## I comandi

```bash
python3 <cartella di questa skill>/scripts/conti.py documenti documenti/           # una riga per ogni fattura elettronica
python3 <cartella di questa skill>/scripts/conti.py foglio "spese evento.xlsx"     # legge un Excel; se i fogli sono più di uno li elenca
python3 <cartella di questa skill>/scripts/conti.py controlla .                    # che cosa non torna, e il quadro
python3 <cartella di questa skill>/scripts/conti.py controlla . --rendiconto       # in più: documento, pagamento e prova per ogni spesa
```

`documenti` lascia vuote la voce e le colonne del pagamento: una fattura dice quando scade, non se è stata pagata. Dei file che
non sono fatture elettroniche dà l'elenco, e quelli li leggi tu. In `controlla` le righe `GUARDA` possono restare, dopo che le hai lette.
`QUADRO INCOMPLETO` vuol dire che a una spesa manca l'importo sulla base del budget: ciò che resta davvero è meno della cifra scritta.
