# Come è fatto Arturo, e da cosa dipende

Arturo sta in mezzo fra te e il modello. Sopra c'è la tua Orsa, la parte della configurazione che è
tua; sotto ci sono Claude Code e il modello di Anthropic. Dentro Arturo alcune skill vengono da
progetti aperti di altre persone, adattati e citati; altri progetti Arturo te li consiglia, e li
installi dalla loro fonte. Questa pagina li mette tutti in fila, con chi li aggiorna.

Il disegno ha due assi. I riquadri dicono di chi è ogni parte: tua, di Arturo, di Anthropic. Le righe
numerate dicono cosa fa per te, in sei strati: le fondamenta (1), il lavoro di ogni giorno (2-4) e la
crescita (5-6). Il contratto dei due assi sta in [`strati.md`](strati.md). È l'unico disegno di Arturo:
il README e `strati.md` lo citano senza copiarlo.

```diagramma
  tu
   │  chiedi, correggi, scrivi come scrivi
   ▼
┌─ Orsa ─────────────── ~/.claude, è tua: gli aggiornamenti non la toccano ─┐
│  6 Orsa: CLAUDE.md · personale/<skill>.md · memoria · todo · handoff      │
│  la tua voce: "Come scrivo" nel CLAUDE.md + personale/humanizer.md        │
│  cresce con le correzioni e con le proposte della Scoperta, col tuo sì    │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ Arturo la legge e la rispetta
┌─ Arturo ─────────────── lo aggiorna chi lo mantiene, con rilasci firmati ─┐
│  cosa fa per te, dalle fondamenta alla crescita:                          │
│    1 Protezione .......... guardie che chiedono un sì, segreti fermati    │
│    2 Metodo .............. brief, freni, fatto vuol dire verificato       │
│    3 Memoria ............. /inizio, /fine, handoff, todo, Melchior        │
│    4 Collegamenti ........ posta, agenda, documenti, pagine web           │
│    5 Scoperta ............ ti propone cosa automatizzare, con le prove    │
│    sempre: Ingresso (/setup, aggiornamenti) · Misura (banchi, /segnala)   │
│                                                                           │
│  il mod, dentro Claude Code: testata, rotazione, redazione dei segreti,   │
│    cache fredda, apertura dei risultati, /dafare                          │
│  manda allo Sportello: eventi d'uso (se li accetti in /setup), /segnala   │
│                                                                           │
│  adattati da progetti aperti, dentro Arturo:                              │
│    humanizer ............. ◄── blader/humanizer (MIT)                     │
│    italiano-semplificato . ◄── ASD-STE100 via AminBlg/SimpleEnglish (MIT) │
│    prompt-master ......... ◄── nidhinjs/prompt-master (MIT)               │
│    intervista e deleghe .. ◄── mattpocock/skills (MIT)                    │
│                                                                           │
│  copiati come sono, dentro Arturo:                                        │
│    diagram-design ........ ◄── cathrynlavery/diagram-design (MIT)         │
│    anatomy ............... ◄── wheresryan22/anatomy (MIT)                 │
│    guide del kit testi ... ◄── micheledalsanto/italian-master (MIT)       │
│                                                                           │
│  li installi dalla loro fonte, i primi quattro col kit visivo:            │
│    Impeccable ............ ◄── pbakaus/impeccable (Apache-2.0)            │
│    Hallmark .............. ◄── Nutlope/hallmark (MIT)                     │
│    Unslop ................ ◄── heydamir/unslop (CC BY 4.0)                │
│    Taste Skill ........... ◄── Leonxlnx/taste-skill (MIT)                 │
│    scrape ................ ◄── D4Vinci/Scrapling (BSD-3)                  │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ hook, skill, comandi, permessi
┌─ Claude Code ───────────────────────────────── di Anthropic, a pagamento ─┐
│  il programma nel terminale: legge e scrive i file, lancia i comandi      │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ la conversazione esce dal tuo computer
                       il modello (Claude, sui server di Anthropic)

┌─ Sportello di Arturo ──────────── server/, un Worker Cloudflare con D1 ───┐
│  riceve da Arturo: eventi d'uso con un id casuale, mai testi o file;      │
│    le segnalazioni di /segnala e il contatto, se lo dai                   │
│  restituisce: le risposte alle tue segnalazioni                           │
│  cosa tiene e per quanto: docs/privacy.md                                 │
└───────────────────────────────────────────────────────────────────────────┘
```

La memoria (strato 3) ha un contratto suo: cosa ricorda, lo schema delle note e cosa esce dal
computer stanno in [`memoria.md`](memoria.md).

## Chi aggiorna cosa

| Progetto | Cosa fa per te | Licenza | Come arriva | Chi lo aggiorna |
|---|---|---|---|---|
| Claude Code | il programma su cui gira tutto | proprietaria, di Anthropic | lo installi tu | Anthropic, da solo |
| Arturo | guardie, metodo, comandi, skill | MIT | `installa.sh`, poi i rilasci firmati | chi mantiene Arturo; si installa da solo alla chiusura della sessione |
| Orsa | le tue istruzioni, la tua voce, la tua memoria | tua | la scrivi tu, con Claude | tu, solo tu |
| Sportello di Arturo (`server/`) | riceve eventi d'uso e segnalazioni, ti dà le risposte | MIT | un Worker Cloudflare: non lo installi, Arturo gli scrive se lo accetti ([`privacy.md`](privacy.md)) | chi mantiene Arturo, con un deploy |
| humanizer | toglie i tic da IA dalla prosa, seguendo la tua voce | MIT | dentro Arturo, adattato in italiano; l'originale inglese accanto | chi mantiene Arturo segue [blader/humanizer](https://github.com/blader/humanizer) e porta le versioni nuove in inglese e in italiano |
| italiano-semplificato | rende chiaro un testo tecnico | MIT | dentro Arturo | chi mantiene Arturo |
| prompt-master | riscrive la tua richiesta prima del lavoro | MIT | dentro Arturo, riscritto | chi mantiene Arturo, a mano dall'origine |
| mattpocock/skills | le domande a giri, le cose da delegare, la procedura guidata e la rispiegazione | MIT | dentro Arturo, riscritto in prompt-master, `/guidami`, lo stile Conciso e `shared/procedura-guidata.sh` | chi mantiene Arturo, a mano dall'origine |
| Impeccable | design delle interfacce | Apache-2.0 | kit visivo ([`kit.md`](kit.md)), anche da `/setup` | chi mantiene Arturo sceglie la versione, tu dici sì |
| Hallmark | pagine nuove che non sembrano generate | MIT | kit visivo ([`kit.md`](kit.md)), anche da `/setup` | come Impeccable |
| Unslop | toglie a una pagina l'aspetto generato | CC BY 4.0 | kit visivo ([`kit.md`](kit.md)), anche da `/setup` | come Impeccable |
| Taste Skill | prova una pagina a cinque larghezze e ne usa i pulsanti | MIT | kit visivo ([`kit.md`](kit.md)), anche da `/setup` | come Impeccable |
| diagram-design | diagrammi editoriali in HTML e SVG | MIT | nel plugin `arturo-grafica`, copiata com'è ([`diagram-design.md`](diagram-design.md)) | chi mantiene Arturo, con `bin/skill-origine.py` |
| anatomy | figure isometriche che spiegano un sistema | MIT | nel plugin `arturo-grafica`, copiata com'è ([`diagram-design.md`](diagram-design.md)) | chi mantiene Arturo, con `bin/skill-origine.py` |
| guide del kit testi | dicono come è fatto un tipo di testo: lettera, newsletter, titolo, scheda | MIT | dentro Arturo, copiate come sono; arrivano nella tua cartella col kit testi ([`kit.md`](kit.md)) | chi mantiene Arturo, a mano dall'origine |
| scrape | legge una pagina web senza browser | BSD-3 | `/setup`, facoltativo | `tools/scrapling/setup.sh` |

## Scrivere: tre lavori, tre posti

Quando scrivi con Claude entrano tre cose diverse, e ognuna ha il suo posto. Il testo tecnico (un
manuale, un messaggio d'errore, un'istruzione) segue `italiano-semplificato`, che lo rende chiaro.
La prosa (un post, un'email, una proposta) segue la tua voce, che sta nella tua Orsa. `humanizer`
toglie dalla prosa i segni della scrittura da IA, e dove la tua voce e una sua regola litigano vince
la tua voce. Il diagramma sta in `skills/humanizer/SKILL.md`, sezione "Tre modi di scrivere".

La tua voce cresce con l'uso: quando correggi un testo che manderai fuori, Claude segna la correzione sul tuo
computer (`arturo voce`) e la rilegge prima del testo dopo. Se tre dicono la stessa cosa ti propone una regola per
`~/.claude/personale/humanizer.md`, e la scrive solo col tuo sì.

Ogni file della scrittura ha un compito solo:

| File | A che cosa serve | Chi lo legge |
|---|---|---|
| `~/.claude/personale/humanizer.md` | la tua voce: i tuoi testi e le tue regole. È tuo | `humanizer`, prima di scrivere e prima di consegnare |
| `~/.claude/data/voce/` | le tue correzioni, solo sul tuo computer | `arturo voce leggi`, prima del testo dopo dello stesso tipo |
| `skills/humanizer/SKILL.md` | come si scrive e si rivede un testo che esce | Claude, a ogni testo per l'esterno |
| `skills/humanizer/references/catalogo.md` | i segni della scrittura da IA, con gli esempi | Claude, in revisione |
| `skills/humanizer/references/voce-cresce.md` | che cosa ti chiede se la voce manca, e come segna una correzione | Claude, solo in quei due casi |
| `commands/voce.md` | `/voce`, che costruisce la tua voce con te | Claude, quando lo lanci |
