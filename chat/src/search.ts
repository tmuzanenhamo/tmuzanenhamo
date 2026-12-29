import library from './library.json';

export type Passage = { title: string; url: string; text: string };
export const PASSAGES: Passage[] = library;

const EMBEDDER = '@cf/baai/bge-small-en-v1.5';
const TAKEN = 5;
const named = PASSAGES.map((one) => `${one.title}. ${one.text}`);

const wordsOf = (text: string): string[] => text.toLowerCase().match(/[a-z0-9+#.]*[a-z0-9+#]/g) ?? [];
const documents = named.map(wordsOf);
const averageLength = documents.reduce((sum, words) => sum + words.length, 0) / documents.length;

/** BM25: rare words count for more, and long passages do not win by being long. */
function byWords(query: string): number[] {
  const asked = [...new Set(wordsOf(query))];
  return documents.map((words) =>
    asked.reduce((score, word) => {
      const times = words.filter((one) => one === word).length;
      if (!times) return score;
      const holding = documents.filter((other) => other.includes(word)).length;
      const rarity = Math.log(1 + (documents.length - holding + 0.5) / (holding + 0.5));
      return score + (rarity * times * 2.5) / (times + 1.5 * (0.25 + (0.75 * words.length) / averageLength));
    }, 0),
  );
}

async function byMeaning(query: string, ai: Ai | undefined): Promise<number[] | null> {
  if (!ai) return null;
  try {
    const made = await ai.run(EMBEDDER, { text: [query, ...named] });
    if (!('data' in made) || !made.data) return null;
    const [asked, ...rest] = made.data;
    const size = (v: number[]) => Math.hypot(...v);
    return rest.map((v) => v.reduce((sum, x, i) => sum + x * asked[i], 0) / (size(v) * size(asked)));
  } catch (error) {
    console.error(JSON.stringify({ event: 'embedding_failed', message: String(error) }));
    return null; // Words alone still find most things.
  }
}

/** Both searches merged by place, since their scores cannot be compared. Returns places in PASSAGES. */
export async function search(query: string, ai: Ai | undefined): Promise<{ found: number[]; meaning: boolean }> {
  const meaning = await byMeaning(query, ai);
  const place = new Map<number, number>();
  for (const scores of [meaning, byWords(query)]) {
    if (!scores) continue;
    const order = scores.map((score, i) => ({ score, i })).filter((one) => one.score > 0);
    order.sort((a, b) => b.score - a.score);
    order.slice(0, 20).forEach(({ i }, rank) => place.set(i, (place.get(i) ?? 0) + 1 / (60 + rank)));
  }
  const found = [...place].sort((a, b) => b[1] - a[1]).slice(0, TAKEN).map(([i]) => i);
  return { found, meaning: meaning !== null };
}
