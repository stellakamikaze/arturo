# Avere il testo della riunione

Nell'ordine, fermandoti al primo che funziona:

1. **Un file che c'è già.** Chiedi con quale programma si è fatta la chiamata: molti salvano da soli la trascrizione, accanto alla
   registrazione, nell'evento del calendario o in un'email. Vanno bene `.vtt`, `.srt`, `.docx` e `.txt`; da un documento in rete si
   scarica il testo. Un PDF diventa testo con `pdftotext -layout`.
2. **Un testo incollato in chat.** Salvalo in un file così com'è, prima di lavorarci: il controllo legge quello.
3. **Gli appunti.** Bastano. Il resoconto allora dice "dagli appunti di…": ciò che non è stato scritto non si può ricostruire.
4. **Solo l'audio o il video.** Se `arturo kit mostra riunioni` non dice che manca whisper, trascrivi su questo computer:

   ```bash
   whisper "riunione.m4a" --language Italian --output_format vtt --output_dir .
   ```

   È lento: può servire molto tempo per un'ora di audio, quindi lancialo in background. La prima volta scarica il modello,
   più di un gigabyte, e l'audio non esce dal computer. Se sul computer c'è `mlx_whisper` guarda le sue opzioni con `--help`:
   scrivono i nomi col trattino. Whisper non dice chi parla: chiedilo alla persona, per le frasi che contano.
   Se whisper manca, proponi di installarlo e aspetta un sì. Le istruzioni sono sulla pagina del progetto,
   `https://github.com/openai/whisper`: serve anche `ffmpeg`.

**Mandare l'audio o il testo a un servizio in rete vuole un sì della persona, detto per quel servizio**: dentro ci sono la voce e le
parole di altri.

**Un controllo prima di partire.** Guarda l'inizio, il centro e la fine. Se il testo si ferma prima della fine della riunione, ripete la
stessa riga molte volte o è in un'altra lingua, la trascrizione è rotta: dillo, e non riempire il buco.

**Per la prossima volta.** Se la persona vuole registrare, ricordale di dirlo prima a tutti e di fermarsi se qualcuno non vuole. Due
abitudini aiutano più di ogni programma: dire a voce "allora decidiamo che…", e chiudere rileggendo chi fa che cosa.
