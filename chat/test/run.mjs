// The real Worker, run here, with only Groq played by a stand-in.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { mode, seen, start } from './groq.mjs';

const [PORT, GROQ] = [8799, 8798];
const at = `http://127.0.0.1:${PORT}`;
const groq = await start(GROQ);
const kept = mkdtempSync(join(tmpdir(), 'ask-'));
const worker = spawn('npx', ['wrangler', 'dev', '--env', 'preview', '--port', PORT, '--ip', '127.0.0.1', '--persist-to', kept, '--var', 'GROQ_API_KEY:test', '--var', `GROQ_BASE_URL:http://127.0.0.1:${GROQ}`], { stdio: 'pipe', detached: true });
let log = '';
worker.stdout.on('data', (d) => (log += d));
worker.stderr.on('data', (d) => (log += d));

const ask = (ip, body = {}, headers = {}) =>
  fetch(`${at}/api/ask`, { method: 'POST', headers: { 'Content-Type': 'application/json', Origin: at, 'CF-Connecting-IP': ip, ...headers }, body: typeof body === 'string' ? body : JSON.stringify({ question: 'horn antenna gain', earlier: [], ...body }) });
const lines = async (reply) => (await reply.text()).trim().split('\n').map((line) => JSON.parse(line));

try {
  for (let i = 0; ; i++) {
    if (await fetch(at).then((r) => r.ok, () => false)) break;
    assert(i < 80, `The Worker did not start:\n${log}`);
    await new Promise((go) => setTimeout(go, 400));
  }

  // One question, from the page's request to its last line.
  const first = await ask('1.1.1.1', { earlier: [{ from: 'agent', text: 'EARLIER' }] });
  assert.equal(first.status, 200);
  const steps = await lines(first);
  assert.deepEqual(steps.map((one) => one.step), ['thinking', 'searching', 'found', 'thinking', 'answer']);
  assert.equal(steps[2].meaning, false);
  assert.equal(steps[4].text, 'The horn antenna reached 15 dB of gain at 8.25 GHz. See  <b>now</b>.');
  assert.equal(steps[4].sources[0].url, 'https://github.com/tmuzanenhamo/Pyramidal-Horn-Antenna');
  assert.match(seen[0].messages.at(-1).content, /<earlier_chat>\nagent: EARLIER/);
  assert(seen[1].messages.some((m) => m.role === 'tool' && /\[1\] Pyramidal-Horn-Antenna/.test(m.content)));

  // What is refused is refused before it counts or reaches the model.
  const before = seen.length;
  assert.equal((await ask('1.1.1.1', {}, { Origin: 'https://elsewhere.example' })).status, 403);
  assert.equal((await ask('1.1.1.1', { question: 'x'.repeat(401) })).status, 400);
  assert.equal((await ask('1.1.1.1', 'not json')).status, 400);
  assert.equal((await ask('1.1.1.1', 'x'.repeat(7000))).status, 413);
  assert.equal((await fetch(`${at}/api/ask`)).status, 405);
  assert.equal(seen.length, before);

  // Three a minute for one address, even all at once; its neighbour is not affected.
  const burst = await Promise.all(Array.from({ length: 6 }, () => ask('1.1.1.1')));
  const codes = burst.map((one) => one.status).sort();
  assert.deepEqual(codes, [200, 200, 429, 429, 429, 429]);
  const no = burst.find((one) => one.status === 429);
  assert.match((await no.json()).error, /wait a minute/);
  assert(Number(no.headers.get('Retry-After')) <= 60);
  assert.equal((await ask('2.2.2.2')).status, 200);

  // An IPv6 visitor is their network, however the address is written.
  for (const ip of ['2001:db8:1:2::1', '2001:0db8:0001:0002:ffff::9', '2001:db8:1:2:3:4:5:6']) assert.equal((await ask(ip)).status, 200);
  assert.equal((await ask('2001:db8:1:2::7')).status, 429);
  assert.equal((await ask('2001:db8:1:3::1')).status, 200);

  // Groq's own limit is said plainly.
  mode.now = 'busy';
  assert.match((await lines(await ask('3.3.3.3'))).at(-1).text, /free limit/);
  mode.now = 'ok';

  // Everybody together: 9 have been counted, so 21 more, then no one.
  const rest = [];
  for (let i = 0; i < 22; i++) rest.push((await ask(`9.9.9.${i}`)).status);
  assert.equal(rest.filter((one) => one === 200).length, 21);
  assert.equal(rest.at(-1), 429);
  assert.match((await (await ask('8.8.8.8')).json()).error, /enough for today/);

  const page = await fetch(at);
  assert.match(page.headers.get('Content-Security-Policy') ?? '', /default-src 'none'/);
  console.log('ok');
} catch (error) {
  console.error(error, log.slice(-1500));
  process.exitCode = 1;
} finally {
  process.kill(-worker.pid);
  groq.close();
  await new Promise((go) => worker.once('exit', go));
  rmSync(kept, { recursive: true, force: true });
}
