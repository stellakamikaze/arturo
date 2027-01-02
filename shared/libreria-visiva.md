# Libreria visiva

Gli strumenti, i repository, le catene di lavoro e gli spunti che Arturo usa quando il risultato si guarda: pagine, diagrammi, figure, grafici, immagini. Leggila prima di scegliere con cosa costruire. Come si lavora e chi vince in un conflitto lo dice `regole-interfaccia.md`, nella stessa cartella: qui ci sono solo gli attrezzi.

La persona può avere la sua parte in `~/.claude/personale/libreria-visiva.md`: cataloghi di stili, identità, metodi suoi. Se il file c'è, leggilo dopo questo. In un conflitto vince il suo.

## Come si legge

Ogni voce ha uno stato:
- **dentro**: arriva con Arturo, la usi subito. `diagram-design` e `anatomy` stanno nel plugin `arturo-grafica`: se non ci sono, `arturo aggiunte accendi grafica`;
- **kit**: arriva col kit visivo, alla versione controllata da Arturo. Se manca, `arturo kit installa visivo` col sì della persona;
- **repertorio**: pacchetto o raccolta che prendi solo se il progetto lo chiede;
- **spunto**: si guarda e se ne prende un'idea, mai la grafica o il codice;
- **da provare**: letto nella fonte, mai usato in un lavoro vero.

## Da dove parti

| Ti serve | Parti da | Se non basta |
|---|---|---|
| Una pagina nuova da convincere o da mostrare | Impeccable, poi Hallmark la costruisce | Spunti dai siti premiati |
| Rifinire o controllare un'interfaccia che c'è già | Impeccable | Unslop, se sembra generata |
| Un cruscotto: numeri che si riaprono e si confrontano | Impeccable, col percorso `cruscotto.md` del kit visivo | Hallmark, `data-viz.md`, per la forma dei grafici |
| Uno schema: flusso, architettura, linea del tempo, mappa | `diagram-design` | svgdiagram, per una forma che manca |
| Una figura che mostra un sistema come un oggetto | `anatomy` | |
| Un grafico con dati veri, fermo | `diagram-design` | |
| Un grafico con dati veri, dentro un'app | la libreria che il progetto usa già | Unovis |
| Un'infografica o una metafora per una slide (imbuto, montagna, strada) | `diagram-design` | svgdiagram |
| Un'immagine (illustrazione, poster) | `prompt-master`, per il prompt | YouMind |
| Le icone | il set che il progetto usa già | Lucide, Tabler, Iconify |

## Catene di lavoro

Con il kit visivo installato le segue la skill `visivo`, che fa anche le domande alla persona.

### Pagina nuova
1. `impeccable context`, sempre per primo.
2. Due o tre spunti da siti veri dello stesso settore: di ognuno prendi un'idea di interazione o di struttura.
3. Hallmark costruisce la pagina.
4. `impeccable document` scrive `DESIGN.md`, e le rifiniture tornano a Impeccable.
5. Verifica: `impeccable audit`, `sloplint --render` di Hallmark, la Parte A di `regole-interfaccia.md`, poi lo screenshot largo e quello da telefono.
6. Prova d'uso: `look.mjs` di Taste Skill apre la pagina a cinque larghezze e fa il gesto principale, anche da telefono.

### Schermo che sembra generato
1. `impeccable context`: il `DESIGN.md` del progetto vince sul gusto di ogni altra skill.
2. L'audit dei segni di Unslop, poi le sue passate.
3. `impeccable audit` sulla pagina costruita, non sui sorgenti.

### Cruscotto
1. I dati veri, poi quattro risposte: chi lo apre, cosa capisce in tre secondi, quale pezzo glielo dice, cosa resta fuori.
2. Il pezzo principale viene dal lavoro di chi lo apre, e prende lo spazio più grande.
3. Impeccable costruisce; la forma dei grafici viene da `data-viz.md` di Hallmark.
4. I totali si rifanno dai dati con uno script, poi la Parte A e la Parte B di `regole-interfaccia.md`.

### Diagramma in un documento o in una slide
1. Scrivi in una frase cosa deve capire chi guarda. Se la frase ne contiene due, i diagrammi sono due.
2. Scegli la forma dal contenuto: passi, tempo, gerarchia, confronto, parti di un sistema, numeri.
3. `diagram-design` lo disegna con i colori del progetto.
4. Se la forma che serve manca, guarda i template di svgdiagram e ridisegnala con `diagram-design`, oppure usa svgdiagram alle condizioni della sua scheda.
5. Esporta in SVG o PNG, e guardalo alla grandezza vera del documento.

### Immagine generata
1. Raccogli il riferimento visivo e le parole esatte della persona: passano intere nel prompt, senza tradurle in specifica tecnica.
2. `prompt-master` scrive il prompt per il generatore scelto.
3. Per più pose dello stesso soggetto chiedi una sola immagine con tutte le pose, poi la ritagli.
4. Un'immagine generata non sostituisce l'anteprima di una pagina: quella è HTML vero, fotografato.

## Strumenti e repository

### Interfacce
| Voce | Cosa fa | Stato | Licenza |
|---|---|---|---|
| [Impeccable](https://github.com/pbakaus/impeccable) | guida, rifinisce e controlla un'interfaccia | kit | Apache-2.0 |
| [Hallmark](https://github.com/nutlope/hallmark) | costruisce pagine nuove da un catalogo di temi | kit | MIT |
| [Unslop](https://github.com/heydamir/unslop) | toglie l'aspetto generato a uno schermo esistente | kit | CC BY 4.0, con credito |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill) | prova una pagina a cinque larghezze e ne usa i pulsanti, propone disposizioni: solo per questi due lavori | kit | MIT |
| [Joy Dashboards](https://github.com/masudurui/joy-dashboards-skill) | uno script che misura il contrasto dai pixel su foto, sfumature e grafici, e percorre la pagina col tasto Tab. Lo stile della skill non si usa: le regole utili sono già in `regole-interfaccia.md`. Scarica da npm Playwright e axe-core | da provare | MIT |
| [Dembrandt](https://github.com/dembrandt/dembrandt) | ricava colori, caratteri e spazi da un sito pubblico | repertorio | MIT |
| [shadcn/ui](https://github.com/shadcn-ui/ui) | componenti da copiare, per React e Tailwind | repertorio | MIT |
| [Tailark](https://github.com/tailark/blocks) | blocchi per pagine di presentazione, sopra shadcn/ui | repertorio | MIT |
| [React Bits](https://github.com/DavidHDev/react-bits) | effetti e animazioni da copiare, per React | repertorio | MIT con Commons Clause: non si rivende come raccolta |
| [Driver.js](https://github.com/nilbuild/driver.js) | visita guidata di una pagina, con ogni framework | repertorio | MIT |
| [Style Dictionary](https://github.com/style-dictionary/style-dictionary) | da un file di token ai fogli di stile | repertorio | Apache-2.0 |

### Diagrammi, figure e grafici
| Voce | Cosa fa | Stato | Licenza |
|---|---|---|---|
| [diagram-design](https://github.com/cathrynlavery/diagram-design) | oltre cinquanta tipi di diagramma in HTML e SVG; importa draw.io, Mermaid, Excalidraw e PlantUML | dentro | MIT |
| [anatomy](https://github.com/wheresryan22/anatomy) | figure isometriche e interattive, anche in A4 | dentro | MIT |
| [svgdiagram](https://svgdiagram.ai/templates) | 1.073 template SVG in 27 categorie, da riempire | repertorio | termini del sito; la skill è MIT |
| [Unovis](https://github.com/f5/unovis) | grafici interattivi dentro un'app, con ogni framework | repertorio | Apache-2.0 |

### Icone
| Voce | Cosa fa | Stato | Licenza |
|---|---|---|---|
| [Lucide](https://github.com/lucide-icons/lucide) | icone a tratto | repertorio | ISC |
| [Tabler Icons](https://github.com/tabler/tabler-icons) | icone a tratto, set più ampio | repertorio | MIT |
| [Iconify](https://github.com/iconify/iconify) | un solo accesso a oltre 200 set | repertorio | MIT; ogni set ha la sua |
| [Lobe Icons](https://github.com/lobehub/lobe-icons) | marchi dei servizi di IA | repertorio | MIT; i marchi restano dei titolari |

### Immagini
| Voce | Cosa fa | Stato | Licenza |
|---|---|---|---|
| `prompt-master` | scrive il prompt per un generatore esterno | dentro | MIT |
| [YouMind](https://github.com/YouMind-OpenLab/ai-image-prompts-skill) | raccolta di prompt per immagini, con un taglio social | repertorio | MIT del curatore; i prompt vengono da altri autori |

## Scheda: svgdiagram

Letta il 13/12/2026 nelle pagine [template](https://svgdiagram.ai/templates), [termini](https://svgdiagram.ai/terms) e nel [repository della skill](https://github.com/tonyzedginidze/svgdiagram-skill). Provata il 25/12/2026 con un testo inventato: una montagna in quattro livelli, coi colori e il carattere scelti, in mezzo secondo. L'SVG è fatto di testo e forme modificabili, col carattere dentro.

- **Cosa dà**: scegli un template, scrivi il contenuto, ricevi un SVG o un PNG. Le categorie più ricche sono grafici (375), framework (244), processi (236), confronti (193), linee del tempo (87) e cicli (74).
- **Quando sì**: per cercare una forma, e per un'infografica o una metafora da slide che `diagram-design` non ha.
- **Quando no**: per uno schema che `diagram-design` disegna già. Lì il risultato segue i colori del progetto e resta sul computer.
- **Cosa esce dal computer**: tutto il testo del diagramma va ai server di svgdiagram. Ogni disegno fatto dalla skill torna con un link di modifica valido 30 giorni. Niente dati di clienti, cifre non pubbliche o nomi di persone: in quei casi ridisegna la forma con `diagram-design`.
- **Costo e account**: modifica, download e uso da un agente sono gratuiti e senza account. Si paga a crediti il disegno fatto dalla loro IA oltre il limite mensile.
- **Licenza**: i diagrammi che fai si usano anche per lavoro e senza attribuzione. I termini vietano di estrarre o ridistribuire i template come raccolta: non copiarli in un repository o in un catalogo.
- **Come si usa**: a mano nel browser; con la skill, `npx skills add tonyzedginidze/svgdiagram-skill` (Node.js 18 o successivo); oppure col server MCP `https://api.svgdiagram.ai/rest/v1/mcp`. La skill e il server si installano solo col sì della persona.
- **Da sapere**: solo alfabeto latino. L'italiano non è fra le lingue delle etichette fisse: la montagna porta sotto "Schematic shape", da tradurre o togliere a mano nell'SVG. Lo script (180 righe, senza dipendenze) si lancia anche senza installare la skill: `node svgdiagram.mjs search | design | render`. La skill aggiunge la riga "Made with svgdiagram.ai", che si toglie con `--no-caption`.

## Spunti

Dai siti si prende l'idea, mai la grafica.

- [Awwwards](https://www.awwwards.com), [CSS Design Awards](https://www.cssdesignawards.com), [FWA](https://thefwa.com): siti premiati, per interazioni e visualizzazioni.
- [Httpster](https://httpster.net): siti scelti a mano, più sobri.
- [Template di svgdiagram](https://svgdiagram.ai/templates): repertorio di forme per i diagrammi.
- [Prompt di Filatov](https://filatov.design/prompts): direzioni visive per poster e immagini. I testi completi sono a pagamento e non si ridistribuiscono.
- [Datawrapper, testo nei grafici](https://www.datawrapper.de/blog/text-in-data-visualizations): come scrivere titoli, etichette e note di un grafico.
- [Web Interface Guidelines](https://github.com/vercel-labs/web-interface-guidelines): regole di mestiere per le interfacce.

## Come entra una voce nuova

1. Apri la fonte e leggi licenza e termini. Senza licenza, la voce resta uno spunto.
2. Scrivi cosa fa che le voci di prima non fanno. Se non c'è niente, non entra.
3. Scrivi cosa esce dal computer e se serve un account.
4. Mettila nella tabella del suo lavoro, con lo stato "da provare". Passa a "repertorio" o "consigliato" solo dopo un lavoro vero, riuscito.
5. Una voce di una sola persona (un'identità, un catalogo suo, un cliente) va in `~/.claude/personale/libreria-visiva.md`, non qui.
