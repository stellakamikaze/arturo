# Crediti e licenze

Arturo ha la licenza MIT (file [`LICENSE`](../LICENSE)). Dentro il repository ci sono anche lavori di altre persone. Questa pagina li elenca tutti: cosa sono, di chi sono, con quale licenza e dove sta il file della licenza.

Chi aggiorna ogni progetto, e come arriva sul tuo computer, sta in [`come-e-fatto.md`](come-e-fatto.md), sezione "Chi aggiorna cosa".

## Skill di altri autori, dentro Arturo

| Cartella | Origine | Autore | Licenza | File della licenza | Forma |
|---|---|---|---|---|---|
| `skills/humanizer/` | [blader/humanizer](https://github.com/blader/humanizer) | Siqi Chen | MIT | `skills/humanizer/LICENSE` | adattata in italiano; l'originale inglese sta accanto |
| `skills/italiano-semplificato/` | [AminBlg/SimpleEnglish](https://github.com/AminBlg/SimpleEnglish) | AminBlg | MIT | `skills/italiano-semplificato/LICENSE` | adattata in italiano |
| `skills/prompt-master/` | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) | Nidhin Joseph Nelson | MIT | `skills/prompt-master/LICENSE` | riscritta |
| `skills/diagram-design/` | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | Cathryn Lavery | MIT | `skills/diagram-design/LICENSE` | copiata com'è |
| `skills/anatomy/` | [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy) | Ryan | MIT | `skills/anatomy/LICENSE` | copiata com'è |
| `kit/testi/generi/` | [micheledalsanto/italian-master](https://github.com/micheledalsanto/italian-master) | Michele Dal Santo | MIT | `kit/testi/generi/LICENSE` | sette guide copiate come sono, senza la skill |

Per le skill copiate com'è, il file `ORIGINE` nella cartella dice il repository e il commit da cui viene la copia.

`skills/diagram-design/` porta anche icone di terzi (Tabler Icons, Simple Icons, Devicon e altre). Le loro licenze stanno in `skills/diagram-design/THIRD_PARTY_LICENSES.md`.

## Parti riscritte da altri progetti

| Dove | Origine | Autore | Licenza | Dove sta l'avviso |
|---|---|---|---|---|
| `shared/procedura-guidata.sh` | [mattpocock/skills](https://github.com/mattpocock/skills) | Matt Pocock | MIT | in testa al file |
| le domande a giri di `prompt-master`, le cose da delegare di `/guidami`, la rispiegazione dello stile Conciso | [mattpocock/skills](https://github.com/mattpocock/skills) | Matt Pocock | MIT | qui e in `come-e-fatto.md`: sono idee riscritte, non copie |
| le guardie della persona (`arturo guardia`) | [hookify](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/hookify) | Anthropic | Apache-2.0 | in testa a `hooks/guardia_persona.py`: idea riscritta, non una copia |

## Font

| File | Font | Autore | Licenza | File della licenza |
|---|---|---|---|---|
| `bin/web/font/atkinson-next.woff2`, `bin/web/font/atkinson-mono.woff2` | Atkinson Hyperlegible Next e Mono | Braille Institute of America | SIL Open Font License 1.1 | `bin/web/font/OFL.txt` |
| `bin/web/font/sorts-mill-goudy.woff2` | Sorts Mill Goudy | Barry Schwartz | SIL Open Font License 1.1 | `bin/web/font/OFL.txt` |

## Progetti che Arturo installa su richiesta

Questi progetti non stanno nel repository. `/setup` li propone, e li installa solo col tuo sì: i primi quattro insieme, col kit visivo ([`kit.md`](kit.md)), senza cambiarli. Accanto a ognuno arriva il file della sua licenza. Ognuno resta del suo autore, con la sua licenza.

| Progetto | Cosa fa | Licenza | Dove se ne parla |
|---|---|---|---|
| [Impeccable](https://github.com/pbakaus/impeccable), di Paul Bakaus | design delle interfacce | Apache-2.0 | [`impeccable.md`](impeccable.md) |
| [Hallmark](https://github.com/Nutlope/hallmark), di Together AI | pagine web nuove | MIT | [`hallmark.md`](hallmark.md) |
| [Unslop](https://github.com/heydamir/unslop), di Damir Sokolovsky ([@heydamir](https://github.com/heydamir)) | toglie a una pagina l'aspetto generato | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | [`kit.md`](kit.md) |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill), di Leon Lin e blueemi | prova una pagina a cinque larghezze e ne usa i pulsanti | MIT | [`kit.md`](kit.md) |
| Scrapling, dietro il comando `scrape` | legge una pagina web senza browser | BSD-3 | `tools/scrapling/README.md` |

## Se manca qualcosa

Se trovi nel repository un lavoro tuo senza il credito giusto, apri una [issue](https://github.com/stellakamikaze/arturo/issues/new/choose) o scrivi al contatto di [`privacy.md`](privacy.md): lo correggiamo.
