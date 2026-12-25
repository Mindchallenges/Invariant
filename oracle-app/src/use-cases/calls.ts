import { hrefOf, pathOf } from "../entities/screens";
import type { Busy } from "./busy";
import type { Cancel, Navigation, Page } from "./ports";
import { createWatched } from "./watched";

/** A screen something asks to be looked at on. */
export interface Call {
  readonly screen: string;
  readonly query: Readonly<Record<string, string>>;
}

/**
 * What a tapped notice asks of the app that is open: it goes there, or, while
 * something is half done, keeps it until its reader has the time (ADR-045 I14).
 */
export interface Calls {
  /** The one that is kept, or null. */
  state(): Call | null;
  watch(changed: () => void): Cancel;
  /** A notice named this address, as the Mac wrote it. */
  came(address: string): void;
  /** The app stands somewhere else now. */
  moved(): void;
  open(): void;
  /** Not now. */
  forget(): void;
}

export interface CallsParts {
  readonly busy: Pick<Busy, "held">;
  readonly page: Pick<Page, "typing">;
  /** The screens this app was built with. */
  readonly screens: readonly string[];
  /** What the app shows now. */
  readonly at: () => Call;
  /** Where the app is served. What follows it in an address is a screen and its query. */
  readonly base: string;
  readonly go: Navigation["go"];
}

export function createCalls({ busy, page, screens, at, base, go }: CallsParts): Calls {
  const kept = createWatched<Call | null>(null);

  function isHere(call: Call): boolean {
    const now = at();
    return hrefOf(call.screen, call.query) === hrefOf(now.screen, now.query);
  }

  function callOf(address: string): Call | null {
    const [path = "", asked = ""] = address.split("?");
    if (path !== base && !path.startsWith(`${base}/`)) return null;
    const call = { screen: pathOf(path.slice(base.length)), query: Object.fromEntries(new URLSearchParams(asked)) };
    return screens.includes(call.screen) && !isHere(call) ? call : null;
  }

  return {
    state: kept.get,
    watch: kept.watch,
    came(address) {
      const call = callOf(address);
      if (call === null) return;
      if (busy.held() || page.typing()) return kept.set(call);
      kept.set(null);
      go(call.screen, call.query);
    },
    moved() {
      const call = kept.get();
      if (call !== null && isHere(call)) kept.set(null);
    },
    open() {
      const call = kept.get();
      kept.set(null);
      if (call !== null) go(call.screen, call.query);
    },
    forget: () => kept.set(null),
  };
}
