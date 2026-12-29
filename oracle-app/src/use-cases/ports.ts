/**
 * The ports of the app, each an Adapter's (docs/patterns, gof.adapter): one thing of the
 * browser or of the Mac, in the words of what the app does with it. They are filled one layer
 * out, in `adapters/`, and a test hands in its own.
 */

import type { Answer } from "../entities/answer";
import type { Last } from "../entities/last";
import type { Assertion, Attestation, PasskeyAsk, PasskeyFault, PasskeyMaking } from "../entities/passkey";
import type { Body, Bytes, Route } from "../entities/route";

/** Takes back what was scheduled. Taking it back twice does nothing. */
export type Cancel = () => void;

/** The time, and what happens later. */
export interface Clock {
  /** Milliseconds since 1970. */
  now(): number;
  after(milliseconds: number, then: () => void): Cancel;
  every(milliseconds: number, then: () => void): Cancel;
}

export interface Asked {
  readonly parts?: Readonly<Record<string, string>>;
  readonly query?: Readonly<Record<string, string>>;
}

/** The reads under `/api/v1`. It answers a problem as a value and never throws. */
export interface Reader {
  read<T>(route: Route<null, T>, asked?: Asked): Promise<Answer<T>>;
}

/** One thing that is asked again and again, with what was last said to it. */
export interface Repeated<T> {
  ask(): Promise<Answer<T>>;
  /** That, for as long as a screen may be drawn from it; null else. It asks nobody, and nothing may be decided on it. */
  last(): Last<T> | null;
}

/** For who polls: what is asked with `again` is remembered, so that its screen is drawn at once the next time. */
export interface KeepingReader extends Reader {
  /**
   * Never for what must go once nobody looks, as what was said in a conversation, and never for a
   * code or a key the Mac could not tell from a newer one: those are asked with `read`.
   */
  again<T>(route: Route<null, T>, asked?: Asked): Repeated<T>;
}

/** The files a route answers: their bytes, with no envelope around them. */
export interface Files {
  read(route: Route<null, Bytes>, asked?: Asked): Promise<Answer<Blob>>;
}

export interface Sending extends Asked {
  /** The most bytes this route takes, where it takes more than the usual. */
  readonly most?: number;
  /**
   * The routes whose answers it changes, where that is less than all of them: what was last said
   * by any other can still be drawn. None for what writes nothing, as a plan.
   */
  readonly changes?: readonly Pick<Route<unknown, unknown>, "path">[];
}

/**
 * What changes something. A port of its own, so that a screen which only reads
 * has nothing in its hands that could send.
 */
export interface Sender {
  /** Too long a body is a problem here already: it is measured before it is sent. */
  send<Q, T>(route: Route<Q, T>, body: Body<Q>, sending?: Sending): Promise<Answer<T>>;
}

/** The query of the address the app stands at, which says what a screen shows. */
export interface Address {
  /**
   * The query of the screen at `path`. Null while the address stands at another, so
   * that no screen is told what another one is to show; and until the page runs in a
   * browser, since an exported page knows no query.
   */
  query(path: string): Readonly<Record<string, string>> | null;
  watch(changed: () => void): Cancel;
}

/**
 * The steps of the browser's history on the screen that is open. Moving inside
 * a screen asks the Mac for nothing, so it goes past the router.
 */
export interface Here {
  /** Shows something more, and Back takes it away again. */
  push(query: Readonly<Record<string, string>>): void;
  /** Says better what is shown, with no step of its own. */
  replace(query: Readonly<Record<string, string>>): void;
  back(): void;
}

/** One text this browser keeps. For how long says whoever makes it. */
export interface Kept {
  read(): string | null;
  /** False where this browser keeps nothing. */
  write(text: string | null): boolean;
}

/** The passkey of whoever holds the device. */
export interface Passkey {
  /** Whether this page may ask for one: over HTTPS, in a browser that has them. */
  can(): boolean;
  /**
   * Asks at once. A browser allows it only inside the tap, so nothing may be
   * waited for between the tap and this.
   */
  assert(ask: PasskeyAsk): Promise<Assertion | PasskeyFault>;
  /** Makes a new one, at once and only inside the tap, as `assert` asks. */
  create(making: PasskeyMaking): Promise<Attestation | PasskeyFault>;
}

/** The page the app runs in, as far as loading it again goes. */
export interface Page {
  /** Whether a field has the keyboard right now. */
  typing(): boolean;
  /** What the page was last loaded again for, or null. */
  loadedFor(): string | null;
  /** Remembers that; false where this browser remembers nothing. */
  rememberLoadedFor(what: string): boolean;
  loadAgain(): void;
}

/** Moving to another screen of the app, named by its path. */
export interface Navigation {
  go(screen: string, query?: Readonly<Record<string, string>>): void;
  /** The same in this one's place, for an address that shows nothing: Back does not lead to it. */
  instead(screen: string, query?: Readonly<Record<string, string>>): void;
}
