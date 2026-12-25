import type { Cancel, Clock } from "../../../sdk/use-cases";

/** After this long unseen, every text of a conversation goes from the page (DEC_ADR_029_D24, D30). */
export const UNSEEN = 60_000;

/** Whether the page is in view. A port, filled in `adapters/`. */
export interface Sight {
  isSeen(): boolean;
  watch(changed: (isSeen: boolean) => void): Cancel;
}

/** Who holds or reads such texts, and what they do about it. */
export interface Listening {
  /** Nobody looks: nothing is asked for any more. */
  readonly left?: () => void;
  /** Nobody has looked for a minute: every text goes. */
  readonly letGo: () => void;
  /** Somebody looks again. */
  readonly back?: () => void;
}

/** Whether somebody looks at a screen, once for all of it. */
export interface Presence {
  isHere(): boolean;
  /** Texts were let go and nobody has looked since: none that comes in now is kept. */
  isBare(): boolean;
  /** How often they were let go. What began before the last time brings none back. */
  times(): number;
  /** Comes at once while somebody looks, else as soon as they do or the screen is left. */
  here(): Promise<void>;
  watch(on: Listening): Cancel;
  start(): void;
  stop(): void;
}

export function createPresence({ sight, clock }: { readonly sight: Sight; readonly clock: Clock }): Presence {
  const listening = new Set<Listening>();
  let waiting: (() => void)[] = [];
  let isHere = true;
  let isBare = false;
  let times = 0;
  let leftAt = 0;
  let due: Cancel | null = null;
  let leave: Cancel | null = null;

  const release = () => {
    const all = waiting;
    waiting = [];
    for (const go of all) go();
  };

  function letGo(): void {
    due = null;
    isBare = true;
    times += 1;
    for (const on of [...listening]) on.letGo();
  }

  function saw(isSeen: boolean): void {
    if (isSeen === isHere) return;
    due?.();
    due = null;
    if (!isSeen) {
      isHere = false;
      leftAt = clock.now();
      due = clock.after(UNSEEN, letGo);
      for (const on of [...listening]) on.left?.();
      return;
    }
    // A browser that stood still has not run the clock.
    if (!isBare && clock.now() - leftAt >= UNSEEN) letGo();
    isHere = true;
    isBare = false;
    for (const on of [...listening]) on.back?.();
    release();
  }

  return {
    isHere: () => isHere,
    isBare: () => isBare,
    times: () => times,
    here: () => (isHere ? Promise.resolve() : new Promise((go) => void waiting.push(go))),
    watch(on) {
      listening.add(on);
      return () => void listening.delete(on);
    },
    start() {
      leave ??= sight.watch(saw);
      // The page may have been opened where nobody saw it.
      saw(sight.isSeen());
    },
    stop() {
      leave?.();
      leave = null;
      due?.();
      due = null;
      release();
    },
  };
}
