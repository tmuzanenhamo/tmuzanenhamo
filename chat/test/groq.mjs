// Stands in for Groq: searches once, then answers from passage 1. Logs what it was sent.
import http from 'node:http';
export const seen = [];
export const mode = { now: 'ok' };
export const start = (port) =>
  new Promise((ready) => {
    const server = http.createServer(async (req, res) => {
      let raw = '';
      for await (const part of req) raw += part;
      const sent = JSON.parse(raw);
      seen.push(sent);
      const reply = (status, body) => res.writeHead(status, { 'Content-Type': 'application/json' }).end(JSON.stringify(body));
      if (mode.now === 'busy') return reply(429, { error: { message: 'slow down' } });
      const looked = sent.messages.some((m) => m.role === 'tool');
      const asked = sent.messages.findLast((m) => m.role === 'user').content.match(/<question>\n([^]*)\n<\/question>/)?.[1] ?? '';
      const message = looked
        ? { role: 'assistant', content: 'The horn antenna reached 15 dB of gain at 8.25 GHz【1†L1-L4】. See https://evil.example <b>now</b>.' }
        : { role: 'assistant', content: null, tool_calls: [{ id: 'c1', type: 'function', function: { name: 'search_pages', arguments: JSON.stringify({ query: asked }) } }] };
      reply(200, { id: 'x', object: 'chat.completion', created: 1, model: sent.model, choices: [{ index: 0, message, finish_reason: looked ? 'stop' : 'tool_calls' }], usage: { prompt_tokens: 1, completion_tokens: 1, total_tokens: 2 } });
    });
    server.listen(port, '127.0.0.1', () => ready(server));
  });
if (process.argv[2] === 'serve') await start(Number(process.argv[3]));
