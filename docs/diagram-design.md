# diagram-design e anatomy: diagrammi e figure, con Arturo

Dal 2/12/2026 Arturo porta due skill di altri autori per le consegne visive. Sono copie dell'originale
così come sono, con la licenza e il credito accanto. Arturo non le riscrive e le segue con i suoi rilasci.

Stanno in un plugin a parte, `arturo-grafica` (circa 8 MB), firmato con la stessa chiave di Arturo. `arturo aggiunte accendi
grafica` lo installa, `spegni grafica` lo toglie. Chi usava già Arturo lo riceve da solo, chi installa adesso lo sceglie
nel secondo tempo di `/setup`. Con Arturo dentro `~/.claude`, la forma di prima, le due skill stanno in `skills/`.

| Skill | Cosa fa | Autore e fonte | Licenza |
|---|---|---|---|
| `diagram-design` | diagrammi editoriali in HTML e SVG: flussi, architetture, linee del tempo, mappe, grafici | Cathryn Lavery, [github.com/cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | MIT, `skills/diagram-design/LICENSE`; icone e marchi in `THIRD_PARTY_LICENSES.md` |
| `anatomy` | figure isometriche e interattive che spiegano un sistema come un oggetto vero, anche come tavola A4 in PDF | Ryan, [github.com/wheresryan22/anatomy](https://github.com/wheresryan22/anatomy) | MIT, `skills/anatomy/LICENSE` |

Il metodo di Arturo le chiede per ogni diagramma e ogni figura dentro una pagina, un documento o una
presentazione. Le regole di interfaccia (`shared/regole-interfaccia.md`) valgono anche sul loro risultato.

## diagram-design

- Disegna un diagramma come pagina HTML con l'SVG dentro, in uno stile editoriale coerente:
  oltre cinquanta tipi, dai flussi alle linee del tempo, dagli schemi di architettura alle mappe.
- Importa un diagramma già fatto con draw.io, Mermaid, Excalidraw o PlantUML.
- Esporta in PNG o SVG, da mettere in un documento o in una slide (gli script usano Python e un browser).
- Al primo diagramma in un progetto chiede lo stile: i colori di un sito, un design system, oppure quello di
  partenza. Il file `PRIVACY.md` accanto dice cosa parte in rete: i font da Google Fonts, quando apri il
  diagramma, e le pagine del sito che indichi per lo stile.

## anatomy

- Costruisce una figura isometrica fatta di pezzi solidi (una base, un carrello, una manopola, un
  quadrante), con un riquadro, un titolo e una lettura dal vivo. Lavora in HTML e SVG senza framework, o in
  React.
- Gli esempi stanno in `skills/anatomy/examples/`: ognuno si costruisce con `node examples/<nome>/build.mjs`.
  Le pagine HTML e i PDF già generati dell'originale non sono nella copia di Arturo (circa 25 MB).
- Ti serve Node.js 20.10 o successivo, e Chrome o Chromium per i controlli.
- Può pubblicare una figura nella galleria pubblica di anatomy con una pull request su GitHub, solo se lo
  chiedi. Prima ti mostra il piano. Per misurare tempo e token legge il log di questa sessione: il piano dice
  cosa manda, e il via lo dai tu.

## Gli altri strumenti visivi

`shared/libreria-visiva.md` raccoglie anche gli altri: pagine, grafici, icone, immagini e siti da guardare. Per ognuno
dice quando usarlo, con quale licenza e, dove serve, cosa esce dal computer.

## Se le avevi installate a parte

Col plugin, le copie di Arturo si chiamano `arturo-grafica:diagram-design` e `arturo-grafica:anatomy`. Se hai già una tua
copia in `~/.claude/skills/`, il nome da solo porta alla tua, e `/system-audit` la segnala come omonimo.
Hai due strade:

- tieni la tua, se la aggiorni da sola dall'autore: scrivi il nome in `~/.claude/personale/sostituzioni.txt`;
- usa quella di Arturo: togli la tua cartella da `~/.claude/skills/`.

## Per chi mantiene Arturo

`skills/<nome>/ORIGINE` fissa repository, commit e i file lasciati fuori. `python3 bin/skill-origine.py
controlla` dice se l'autore ha pubblicato un commit nuovo; `porta <nome>` lo copia. Il passaggio completo sta
in `docs/manutenzione.md`.
