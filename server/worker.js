// Il Worker di Arturo: collega logica.js e archivio.js a D1 (env.DB), all'invio email (env.POSTA) e a Telegram.
// Deploy e query utili: server/README.md.
import { EmailMessage } from "cloudflare:email";
import { gestisci, programmato, mime, avvisoTelegram, intestazioneTask } from "./logica.js";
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

// Il limite per IP: binding Rate Limiting LIMITE_EVENTI, LIMITE_MODULI e LIMITE_SITO (wrangler.toml). La chiave è
// l'IP di chi chiama, che il Worker non salva. Senza binding lascia passare; senza LIMITE_SITO i download usano LIMITE_MODULI.
function limite(env) {
  return async (tipo, request) => {
    const binding = tipo === "eventi" || tipo === "volta" ? env.LIMITE_EVENTI : tipo === "sito" ? (env.LIMITE_SITO || env.LIMITE_MODULI) : env.LIMITE_MODULI;
    if (!binding) return true;
    // Volta usa il binding degli eventi con una chiave sua: non consuma il limite di Arturo sulla stessa rete (#7503).
    const ip = request.headers.get("cf-connecting-ip") || "senza-ip";
    const { success } = await binding.limit({ key: tipo === "volta" ? `volta:${ip}` : ip });
    return success;
  };
}

export default {
  async fetch(request, env, ctx) {
    return gestisci(request, { archivio: archivio(env), posta: posta(env), avviso: avvisoTelegram(env), token: env.RIEPILOGO_TOKEN,
      limite: limite(env), leggi: env.LEGGI_SEGNALAZIONI || "", versione: env.VERSIONE_SERVER || "", dopo: (p) => ctx.waitUntil(p) });
  },
  async scheduled(evento, env, ctx) {
    ctx.waitUntil(programmato({ archivio: archivio(env), posta: posta(env), avviso: avvisoTelegram(env),
      leggi: env.LEGGI_SEGNALAZIONI || "" }));
  },
};
