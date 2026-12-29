const $ = (id) => document.getElementById(id);
const [chat, form, box, send, status] = ['chat', 'form', 'question', 'send', 'status'].map($);
const parts = [...document.querySelectorAll('#path li')];
const still = matchMedia('(prefers-reduced-motion: reduce)');
const pause = (ms) => new Promise((go) => setTimeout(go, still.matches ? 0 : ms));
const FAILED = 'Sorry, I could not be reached. Please try again.';
let looked = { done: [], off: [] }; // What the last search lit.
const said = []; // The last few turns, so a follow-up question makes sense.

function light(now, done = [], off = []) {
  for (const li of parts) {
    const name = li.dataset.part;
    li.className = off.includes(name) ? 'off' : now.includes(name) ? 'on' : done.includes(name) ? 'done' : '';
  }
}

// Everything is written as text, never as HTML.
function write(kind, text) {
  $('empty')?.remove();
  const p = document.createElement('p');
  p.className = `said ${kind}`;
  p.textContent = text;
  chat.append(p);
  chat.scrollTop = chat.scrollHeight;
  return p;
}

async function show(line) {
  if (line.step === 'thinking') {
    light(['agent'], ['question']);
    status.textContent = 'Thinking';
    await pause(250);
  } else if (line.step === 'searching') {
    light(['search'], ['question', 'agent']);
    status.textContent = `Searching for "${line.query}"`;
    await pause(300);
  } else if (line.step === 'found') {
    const off = line.meaning ? [] : ['meaning'];
    looked = { done: ['search', 'meaning', 'words', 'merge'], off };
    light(['meaning', 'words'], ['question', 'agent', 'search'], off);
    await pause(350);
    light(['merge'], ['question', 'agent', 'search', 'meaning', 'words'], off);
    status.textContent = `Reading ${line.titles.join(', ')}`;
    await pause(450);
  } else if (line.step === 'answer') {
    light(['answer'], ['question', 'agent', ...looked.done], looked.off);
    status.textContent = '';
    const p = write('agent', '');
    const words = line.text.split(/(?<=\s)/);
    for (let i = 0; i < words.length; i += 2) {
      p.textContent += words.slice(i, i + 2).join('');
      chat.scrollTop = chat.scrollHeight;
      await pause(18);
    }
    if (line.sources.length) {
      const from = document.createElement('p');
      from.className = 'sources';
      from.append('From ');
      line.sources.forEach((one, i) => {
        const a = Object.assign(document.createElement('a'), { href: one.url, textContent: one.title, target: '_blank', rel: 'noopener' });
        from.append(i ? ', ' : '', a);
      });
      chat.append(from);
      chat.scrollTop = chat.scrollHeight;
    }
    said.push({ from: 'agent', text: line.text });
    light([], ['question', 'agent', 'answer', ...looked.done], looked.off);
  } else if (line.step === 'failed') {
    write('failed', line.text);
  }
  return line.step === 'answer' || line.step === 'failed';
}

async function ask(question) {
  const earlier = said.slice(-4);
  write('visitor', question);
  send.disabled = true;
  looked = { done: [], off: [] };
  light(['question']);
  let ended = false;
  try {
    const reply = await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question, earlier }) });
    if (!reply.ok) {
      const { error } = await reply.json().catch(() => ({}));
      write('failed', error ?? FAILED);
      ended = true;
      return;
    }
    const reader = reply.body.pipeThrough(new TextDecoderStream()).getReader();
    let held = '';
    for (;;) {
      const { value, done } = await reader.read();
      held += value ?? '';
      const lines = held.split('\n');
      held = lines.pop();
      for (const line of lines) {
        const step = JSON.parse(line);
        if (step.step === 'answer') said.push({ from: 'visitor', text: question });
        ended = (await show(step)) || ended;
      }
      if (done) break;
    }
  } catch {
    // Said below.
  } finally {
    if (!ended) write('failed', FAILED);
    if (!parts.some((li) => li.dataset.part === 'answer' && li.className === 'done')) light([]);
    status.textContent = '';
    send.disabled = false;
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const question = box.value.trim();
  if (question.length < 2 || send.disabled) return;
  box.value = '';
  box.style.height = '';
  ask(question);
  box.focus();
});
box.addEventListener('keydown', (event) => {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  form.requestSubmit();
});
box.addEventListener('input', () => {
  box.style.height = '';
  box.style.height = `${box.scrollHeight + 3}px`;
});
$('ideas').addEventListener('click', (event) => {
  if (event.target.tagName === 'BUTTON') ask(event.target.textContent);
});
