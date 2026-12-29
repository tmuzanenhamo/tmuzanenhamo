import { DurableObject } from 'cloudflare:workers';

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;

/** Per visitor, and for everybody: the free model stops at about 100 calls a day, and a question takes up to three. */
export const LIMITS = { perMinute: 3, perDay: 10, everybodyPerDay: 30 } as const;

export type Verdict = { ok: true; left: number } | { ok: false; reason: 'minute' | 'day' | 'everybody'; retryAfter: number };

/** An IPv6 visitor usually holds a whole /64, so that is what counts as one address. */
export function networkOf(ip: string): string {
  if (!ip.includes(':') || ip.includes('.')) return ip.replace(/^.*:/, '');
  const [head, tail] = ip.toLowerCase().split('::');
  const start = head ? head.split(':') : [];
  const end = tail ? tail.split(':') : [];
  const gap = tail === undefined ? 0 : 8 - start.length - end.length;
  const full = [...start, ...Array<string>(Math.max(gap, 0)).fill('0'), ...end];
  return full.slice(0, 4).map((part) => part.replace(/^0+(?=.)/, '')).join(':');
}

/**
 * One object counts every question, so two sent at once cannot both take the last place.
 * It keeps a salted hash of the address, never the address, and forgets it after a day.
 */
export class Limits extends DurableObject {
  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    ctx.storage.sql.exec('CREATE TABLE IF NOT EXISTS asked (visitor TEXT NOT NULL, at INTEGER NOT NULL)');
    ctx.storage.sql.exec('CREATE TABLE IF NOT EXISTS salt (value TEXT NOT NULL)');
  }

  async take(ip: string): Promise<Verdict> {
    const visitor = await this.hash(networkOf(ip));
    // Nothing below waits, so no other question can be counted in between.
    const now = Date.now();
    const sql = this.ctx.storage.sql;
    sql.exec('DELETE FROM asked WHERE at <= ?', now - DAY);
    const all = sql.exec<{ visitor: string; at: number }>('SELECT visitor, at FROM asked ORDER BY at').toArray();
    const mine = all.filter((one) => one.visitor === visitor);
    const recent = mine.filter((one) => one.at > now - MINUTE);

    const wait = (oldest: { at: number }, span: number) => Math.ceil((oldest.at + span - now) / 1000);
    if (mine.length >= LIMITS.perDay) return { ok: false, reason: 'day', retryAfter: wait(mine[0], DAY) };
    if (recent.length >= LIMITS.perMinute) return { ok: false, reason: 'minute', retryAfter: wait(recent[0], MINUTE) };
    if (all.length >= LIMITS.everybodyPerDay) return { ok: false, reason: 'everybody', retryAfter: wait(all[0], DAY) };

    sql.exec('INSERT INTO asked (visitor, at) VALUES (?, ?)', visitor, now);
    await this.ctx.storage.setAlarm(now + DAY + MINUTE);
    return { ok: true, left: LIMITS.perDay - mine.length - 1 };
  }

  async alarm(): Promise<void> {
    this.ctx.storage.sql.exec('DELETE FROM asked WHERE at <= ?', Date.now() - DAY);
  }

  private async hash(network: string): Promise<string> {
    const sql = this.ctx.storage.sql;
    const kept = sql.exec<{ value: string }>('SELECT value FROM salt').toArray()[0];
    const salt = kept?.value ?? crypto.randomUUID();
    if (!kept) sql.exec('INSERT INTO salt (value) VALUES (?)', salt);
    const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${salt}|${network}`));
    return [...new Uint8Array(bytes)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
  }
}
