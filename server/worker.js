// Il Worker di Arturo: collega logica.js e archivio.js a D1 (env.DB), all'invio email (env.POSTA) e a Telegram.
// Deploy e query utili: server/README.md.
import { EmailMessage } from "cloudflare:email";
import { gestisci, programmato, mime, avvisoTelegram, intestazioneTask, limitePerRete } from "./logica.js";
import { archivio as archivioD1 } from "./archivio.js";

// Le installazioni di chi mantiene Arturo (A6, 23/11/2026): var INSTALLAZIONI_INTERNE, prime 8 cifre separate da virgole.
const archivio = (env) => archivioD1(env.DB, { interne: env.INSTALLAZIONI_INTERNE || "" });

// Dal 5/11/2026 l'email porta anche l'HTML e, se il Worker ha INTESTAZIONE_TASK e TASK_PROGETTO, un header per task.
function posta(env) {
  return async ({ oggetto, testo, html = "", task = [] }) => {
    const intestazioni = task.map((t) => intestazioneTask(env.INTESTAZIONE_TASK, env.TASK_PROGETTO, t)).filter(Boolean);
    const grezzo = mime({ da: env.MITTENTE, a: env.DESTINATARIO, oggetto, testo, html, intestazioni });
    await env.POSTA.send(new EmailMessage(env.MITTENTE, env.DESTINATARIO, grezzo));
  };
}

export default {
  async fetch(request, env, ctx) {
    return gestisci(request, { archivio: archivio(env), posta: posta(env), avviso: avvisoTelegram(env), token: env.RIEPILOGO_TOKEN,
      limite: limitePerRete(env), leggi: env.LEGGI_SEGNALAZIONI || "", testoEmail: env.TESTO_NELLE_EMAIL === "si", aggiunteEmail: env.AGGIUNTE_NELLE_EMAIL === "si", versione: env.VERSIONE_SERVER || "", dopo: (p) => ctx.waitUntil(p) });
  },
  async scheduled(evento, env, ctx) {
    ctx.waitUntil(programmato({ archivio: archivio(env), posta: posta(env), avviso: avvisoTelegram(env),
      leggi: env.LEGGI_SEGNALAZIONI || "" }));
  },
};
