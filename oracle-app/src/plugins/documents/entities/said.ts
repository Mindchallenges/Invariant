/**
 * An address outside that may be opened. The Mac has looked at it already; the
 * page looks again, since this is the one thing here a browser would run.
 */
export function outside(address: string | undefined): string | null {
  return address !== undefined && /^(https?:\/\/|mailto:)/i.test(address) ? address : null;
}

const evenly = (text: string) => text.replace(/[‘’]/g, "'").replace(/[“”]/g, '"').trim().toLowerCase();

/** Whether a page's title says a need's already, a number before it or not. */
export const isSaidIn = (title: string, need: string): boolean => evenly(title).endsWith(evenly(need));
