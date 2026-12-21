# Sicurezza

## Cosa segnalare qui

Segnala in privato se trovi:

- un segreto o un dato personale dentro il repository (una password, un token, una chiave, un nome o un indirizzo che non dovrebbe esserci);
- un modo per aggirare una guardia di Arturo;
- un modo per far installare un aggiornamento senza la firma dei rilasci, da solo o con `/aggiorna`.

I rilasci di Arturo sono tag firmati con una chiave SSH ed25519, impronta
`SHA256:IoYVqxkPVwvac2DtQb0dBx7HwUjA7077mDpLDqwKMKY`. La chiave pubblica è in
`firme/rilasci.allowed_signers`. L'aggiornamento automatico e `/aggiorna` installano solo l'ultimo
tag che questa chiave ha firmato, e mai `main`. La chiave che verifica è l'ancora in
`~/.claude/arturo/rilasci.allowed_signers`, scritta alla prima verifica: la cambia solo un aggiornamento
verificato con la chiave di prima, mai la copia da verificare. Anche la prima installazione con `installa.sh` installa solo l'ultimo tag firmato: lo
script ha la chiave scritta dentro, e la pagina `/inizia/` fa confrontare lo script del sito con quello
del ramo `landing-v2` su GitHub. I due comandi `claude plugin` della guida installano il rilascio che il
catalogo indica senza controllare la firma prima: la controlla l'avvio di Arturo, sulla copia installata.
Se l'ultimo tag non ha una firma valida, Arturo dice "possibile compromissione: non aggiornare, segnala a chi mantiene
Arturo": è il caso da segnalare qui.

**Come riconoscere un messaggio di chi mantiene Arturo.** Il mittente di un'email si può falsificare. Un messaggio
vero su un allarme cita il numero di un avviso firmato: `arturo avvisi N` lo scarica e ne verifica la firma con la
chiave che hai già. Se il comando non risponde "AVVISO VERIFICATO", non seguire il messaggio. Lo stesso controllo si
fa anche senza Arturo, da una cartella vuota, con il numero al posto di `N`:

```bash
git init -q . && git fetch -q --depth=1 https://github.com/stellakamikaze/arturo.git refs/tags/avviso-N:refs/tags/avviso-N
git -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$HOME/.claude/arturo/rilasci.allowed_signers" verify-tag avviso-N
git cat-file tag avviso-N
```

Vale solo se la seconda riga dice `Good "git" signature` con l'impronta scritta qui sopra, e la terza mostra lo stesso
numero e una data `scade` non passata.

Il motivo è semplice: una segnalazione pubblica avvisa anche chi potrebbe
approfittarne.

## Come segnalare

Usa il pulsante **"Report a vulnerability"** nella scheda Security del
repository:
<https://github.com/stellakamikaze/arturo/security/advisories/new>

Descrivi cosa hai trovato e dove. Se puoi, aggiungi i passi per riprodurlo.

## Cosa succede dopo

La segnalazione resta privata finché il problema non è chiuso. Nessuna
promessa di tempi: vale quanto detto nella sezione "Autore e manutenzione"
del README. Le issue vengono lette, ma non c'è obbligo di risposta né di fix.

## Cosa NON serve segnalare qui

Un falso positivo di una guardia — un comando legittimo che chiede conferma —
non è un problema di sicurezza. Non lo è neanche l'avviso "firma non verificabile":
vuol dire che git o OpenSSH sono troppo vecchi per controllare la firma dei rilasci
(servono git 2.34 e OpenSSH 8.2). Si risolve aggiornandoli. Quello si segnala con `/segnala`, oppure in una
issue normale col comando esatto (vedi il Troubleshooting nel README).
