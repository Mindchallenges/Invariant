import type { Cancel, Clock } from "../src/use-cases/ports";

/** A clock that moves only when a test moves it. */
export function createHandClock(): Clock & { pass(milliseconds: number): Promise<void> } {
  let now = 1_000_000;
  const due = new Set<{ at: number; then: () => void; every: number | null }>();
  const schedule = (milliseconds: number, then: () => void, every: number | null): Cancel => {
    const entry = { at: now + milliseconds, then, every };
    due.add(entry);
    return () => void due.delete(entry);
  };
  return {
    now: () => now,
    after: (milliseconds, then) => schedule(milliseconds, then, null),
    every: (milliseconds, then) => schedule(milliseconds, then, milliseconds),
    async pass(milliseconds) {
      const end = now + milliseconds;
      for (;;) {
        const next = [...due].filter((one) => one.at <= end).sort((a, b) => a.at - b.at)[0];
        if (next === undefined) break;
        now = next.at;
        if (next.every === null) due.delete(next);
        else next.at += next.every;
        next.then();
        await settled();
      }
      now = end;
    },
  };
}

/** Lets every answer that is already there arrive. */
export async function settled(): Promise<void> {
  for (let turn = 0; turn < 40; turn += 1) await Promise.resolve();
}
