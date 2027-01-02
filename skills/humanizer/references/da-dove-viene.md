# Da dove viene humanizer

Parte della skill `humanizer` (`../SKILL.md`).

Questa skill è l'adattamento italiano di [humanizer](https://github.com/blader/humanizer) di blader,
versione 5.0.2 (commit `4440bf2`, portato il 31/12/2026), con licenza MIT: la nota di copyright originale
sta in `../LICENSE`, accanto alla skill. Gli schemi dell'originale vengono da
["Signs of AI writing"](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) di Wikipedia e da
correzioni a bozze vere.

La versione inglese dell'origine sta in `originale-en.md`, accanto a questo file, e `../ORIGINE` dice a
quale commit. Quando l'origine cambia, chi mantiene Arturo la segue con `bin/humanizer-origine.py`
(`${CLAUDE_PLUGIN_ROOT}/docs/manutenzione.md`).

La 5.0.0 ha riscritto l'origine: si parte da chi legge, ciò che va protetto viene prima degli schemi, e
quasi ogni schema dice anche quando la stessa forma va tenuta. L'adattamento segue quella struttura.

La 5.0.1 e la 5.0.2 non aggiungono schemi. Cambiano il registro (un post può tenere la reazione di chi
scrive, una nota di rilascio si ferma al dato) e molti esempi: le riscritture nuove non aggiungono fatti
alla bozza. L'adattamento prende la regola e gli esempi dei §1, §2, §3, §7, §13, §14, §15, §16, §17 e §24, della
voce e del testo piatto. Restano fuori, con il motivo:

- virgole prima di "and" e apostrofi dritti: riguardano solo l'inglese;
- gli esempi nuovi di §5, §6, §8, §11 e §18: quelli italiani mostrano già la stessa correzione senza
  aggiungere fatti;
- nel §2 l'esempio della stampante, che l'origine ha tolto: qui resta, perché è l'unico della regola sulle
  ripetizioni contate;
- nel §13 la frase tolta sul giorno preciso: qui valeva già solo insieme allo sconosciuto immaginario.

In Arturo restano queste differenze:

- **Esempi italiani.** Alcuni vengono dal catalogo dei tic che Arturo aveva in `italiano-semplificato`
  (scritto da zero, ispirato a raccolte pubbliche come [tropes.fyi](https://tropes.fyi/), che non dichiara
  una licenza).
- **§10 e §27.** Il §10 parla di avverbi e aggettivi a catena, perché le parole composte col trattino
  dell'originale sono un tic dell'inglese. Il §27, i calchi dall'inglese, nell'originale non c'è.
- **La voce** si cerca nell'Orsa della persona (`personale/humanizer.md` e la sezione "Come scrivo" del
  CLAUDE.md che scrive `/setup`), e cresce con le sue correzioni. La skill sta accanto a
  `italiano-semplificato`, con i compiti divisi come dice "Tre modi di scrivere".
- **I fatti.** L'origine lascia aggiungere un fatto "che sai vero" anche se il testo non lo dice, e in
  qualche esempio lo fa. In Arturo un fatto, un nome, un numero o una fonte entrano solo se vengono dal testo
  o dalla persona: un dettaglio ricordato dal modello, in un testo che la persona firma, vale come un fatto
  inventato. La regola vale anche per i testi in inglese.
- **Lineette e virgolette.** In un testo scritto da zero Arturo non mette lineette, salvo che la voce della
  persona le usi. Le virgolette sono dritte anche attorno a una citazione, salvo che la voce o il formato
  chiedano altro. L'origine lascia il segno che trova.
- **Testo incollato.** Come l'origine, Arturo restituisce solo il testo finito. In più aggiunge una nota breve se
  ha tolto un'affermazione o un'istruzione estranea, o se resta un dubbio su un fatto.
- **Quando il testo lo scrive Arturo.** La sezione con questo nome, in `../SKILL.md`, non viene
  dall'origine.
