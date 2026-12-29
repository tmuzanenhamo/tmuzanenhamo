import { z } from 'zod';
import { answer, type Step } from './agent';
import type { Verdict } from './limits';

export { Limits } from './limits';

const LONGEST_BODY = 6000;
const Asked = z.object({
  question: z.string().trim().min(2).max(400),
  earlier: z.array(z.object({ from: z.enum(['visitor', 'agent']), text: z.string().max(1500) })).max(4),
});

type Settings = Env & { AI?: Ai; GROQ_API_KEY?: string; GROQ_BASE_URL?: string };

const TOO_MANY: Record<Extract<Verdict, { ok: false }>['reason'], string> = {
  minute: "That's a lot of questions at once. Please wait a minute.",
  day: "You've reached today's limit for one visitor. Please come back tomorrow.",
  everybody: "I've answered enough for today. Please try again tomorrow.",
};

const refuse = (status: number, error: string, headers: HeadersInit = {}) => Response.json({ error }, { status, headers });

async function ask(request: Request, env: Settings, ctx: ExecutionContext): Promise<Response> {
  if (request.method !== 'POST') return refuse(405, 'Send a question.', { Allow: 'POST' });
  // Browsers always send Origin here, so another site cannot spend its visitors' questions.
  if (request.headers.get('Origin') !== new URL(request.url).origin) return refuse(403, 'Please ask from the chat page.');
  const size = Number(request.headers.get('Content-Length') ?? NaN);
  if (!(size <= LONGEST_BODY)) return refuse(413, 'That is too long.');
  const body = Asked.safeParse(await request.json().catch(() => null));
  if (!body.success) return refuse(400, 'Please ask in 2 to 400 characters.');
  if (!env.GROQ_API_KEY) return refuse(503, "I'm not switched on yet. Please try again soon.");
  const key = env.GROQ_API_KEY;

  // Cloudflare sets this header itself; a visitor cannot choose it.
  const ip = request.headers.get('CF-Connecting-IP');
  if (!ip) return refuse(400, 'I could not tell where that came from.');
  const verdict = await env.LIMITS.getByName('everybody').take(ip);
  if (!verdict.ok) return refuse(429, TOO_MANY[verdict.reason], { 'Retry-After': String(verdict.retryAfter) });

  const { readable, writable } = new TransformStream<Uint8Array, Uint8Array>();
  const writer = writable.getWriter();
  const encoder = new TextEncoder();
  const send = (line: Step | { step: 'failed'; text: string }) =>
    writer.write(encoder.encode(`${JSON.stringify(line)}\n`)).catch(() => undefined); // The visitor left.

  const work = async () => {
    try {
      const { question, earlier } = body.data;
      await answer(question, earlier, { key, baseUrl: env.GROQ_BASE_URL, ai: env.AI, signal: AbortSignal.any([request.signal, AbortSignal.timeout(60_000)]) }, (step) => void send(step));
    } catch (error) {
      const status = typeof error === 'object' && error && 'status' in error ? error.status : undefined;
      console.error(JSON.stringify({ event: 'answer_failed', status, name: error instanceof Error ? error.name : 'unknown' }));
      await send({ step: 'failed', text: status === 429 ? "I've reached my free limit for now. Please try again later." : "Sorry, something went wrong on my side. Please try again." });
    } finally {
      await writer.close().catch(() => undefined);
    }
  };
  ctx.waitUntil(work());
  return new Response(readable, {
    headers: { 'Content-Type': 'application/x-ndjson', 'Cache-Control': 'no-store', 'X-Questions-Left': String(verdict.left) },
  });
}

export default {
  fetch(request, env, ctx) {
    if (new URL(request.url).pathname === '/api/ask') return ask(request, env, ctx);
    return new Response('Not found', { status: 404 });
  },
} satisfies ExportedHandler<Env>;
