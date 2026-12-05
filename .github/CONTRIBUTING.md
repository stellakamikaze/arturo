# Contribuire ad Arturo

Grazie per l'interesse. Questa pagina dice come aiutare, anche se non programmi.

Arturo lo mantiene una persona sola. Ogni segnalazione viene letta, ma non c'è promessa di risposta né di correzione, come dice il [README](../README.md#autore-e-manutenzione).

## Segnalare un problema o un'idea

Hai tre strade. Scegli la prima che puoi usare.

1. **Da Claude Code, con Arturo installato:** scrivi `/segnala`. Claude scrive la segnalazione senza nomi né segreti e la manda a chi mantiene Arturo. Con `/segnala stato` leggi la risposta.
2. **Da GitHub:** apri una [issue](https://github.com/stellakamikaze/arturo/issues/new/choose) e scegli il modello: problema, proposta o integrazione.
3. **Per un problema di sicurezza:** non aprire una issue pubblica. Segui [`SECURITY.md`](../SECURITY.md).

Una buona segnalazione dice tre cose: cosa hai fatto, cosa ti aspettavi, cosa è successo. Se una guardia ha chiesto conferma per un comando innocuo, copia il comando esatto.

Prima di scrivere, togli dal testo nomi di persone, indirizzi email, nomi di clienti e percorsi del tuo computer.

## Proporre una skill

Hai creato una skill con `/creaskill` e pensi che serva ad altri? Scrivi `/proponi`. Claude la ripulisce con te da nomi e dati, ti mostra il testo e la manda solo dopo il tuo sì.

## Proporre una modifica al codice o ai testi

1. Fai un fork del repository e crea un ramo da `dev`. Il ramo `main` riceve solo i rilasci firmati: una pull request verso `main` viene chiusa.
2. Fai una modifica sola per pull request. Una modifica piccola si legge e si unisce prima.
3. Se correggi un difetto, aggiungi un caso al banco di prova del componente, nella cartella `tests/`. Il caso deve fallire senza la tua correzione e passare con la correzione.
4. Lancia il gate sui file che hai toccato. Deve finire senza righe `ROSSO`:

   ```bash
   bash tests/verifica-allineamento.sh --toccati
   ```

   Il gate vuole `bash`, `git`, `python3` con PyYAML, `node` e Claude Code. Se non riesci a lanciarlo, scrivilo nella pull request.
5. Apri la pull request verso `dev`. Nel testo scrivi cosa cambia per chi usa Arturo e come l'hai provato.

Regole per i testi e per il codice:

- Arturo parla italiano. Scrivi frasi corte, con parole comuni. Chi legge può non aver mai aperto un terminale.
- Niente nomi di persone, indirizzi email veri, nomi di computer o percorsi di una macchina vera. Negli esempi usa nomi finti, come `/Users/x` o `mario.rossi@esempio.org`. Il controllo `tests/igiene.py` lo verifica a ogni push.
- Niente segreti: password, token, chiavi.
- Python usa solo la libreria standard e gira dalla versione 3.8.
- Una guardia non si allenta per comodità. Se una guardia sbaglia, il caso sbagliato entra nel suo banco.

Le regole complete per chi mantiene Arturo stanno in [`docs/manutenzione.md`](../docs/manutenzione.md). Come è fatto Arturo sta in [`docs/come-e-fatto.md`](../docs/come-e-fatto.md).

## Licenza dei contributi

Arturo ha la licenza MIT. Quando mandi un contributo, accetti che esca con la stessa licenza. Se porti codice o testo scritto da altri, dillo nella pull request e indica la sua licenza: l'elenco di ciò che Arturo prende da altri sta in [`docs/crediti.md`](../docs/crediti.md).

## Comportamento

Chi partecipa segue il [codice di condotta](CODE_OF_CONDUCT.md).
