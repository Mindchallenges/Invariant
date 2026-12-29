import { type Signoff, type Ways, getSigningRequest, postSigningDecline, postSigningSign } from "../entities/contract";
import { type Draft, NOTHING, draftOf, saidIn, textOf, written } from "../entities/draft";
import {
  type Answer,
  type Busy,
  type Cancel,
  type Clock,
  type KeepingReader,
  type Kept,
  type Passkey,
  type PasskeyFault,
  type Problem,
  type Sender,
  createSigning,
  createWatched,
  happened,
} from "../../../sdk/use-cases";
import { NOT_ARRIVED, type NotArrived, createNewest } from "./newest";

/** What the user answers: a yes, or a no, which may ask for another way by its id. */
export type Deed = { readonly what: "sign" } | { readonly what: "decline"; readonly way: string | null };

export type WhyNot = Problem | { readonly kind: PasskeyFault } | NotArrived;

export interface DecidingState {
  /** As the Mac last said it; null before that. */
  readonly request: Signoff | null;
  /** Why it could not be read just now. */
  readonly problem: Problem | null;
  /** The other ways as they were last offered: one that was asked for stays on the screen. */
  readonly others: Ways | null;
  readonly draft: Draft;
  /** The one answer that is on its way. */
  readonly doing: Deed | null;
  /** It was sent and nobody answered: it is being looked for. */
  readonly unsure: boolean;
  readonly fault: { readonly deed: Deed; readonly why: WhyNot } | null;
  /** What was answered here; null while it is open, and where it was answered elsewhere. */
  readonly answered: Deed | null;
}

/**
 * One request and the one answer to it. What is typed is kept apart from what the
 * Mac says, so a refresh and a refusal leave it alone.
 */
export interface Deciding {
  state(): DecidingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** @param way the way it is typed to, or null for the note of a no */
  write(way: string | null, text: string): void;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  /** @param way the way asked for instead, or null */
  decline(way: string | null): Promise<void>;
  /** Puts away what went wrong. */
  forgive(): void;
}

export interface DecidingParts {
  readonly id: string;
  readonly reader: KeepingReader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  readonly kept: Kept;
}

const SIGN: Deed = { what: "sign" };

/** What of a request says that something has come of it. */
const standsAs = ({ state, said }: Signoff): string => JSON.stringify([state, said]);

/** Whether a request that ended like this may have ended by that answer. */
const endsAs = (deed: Deed, { state }: Signoff): boolean => state === (deed.what === "sign" ? "signed" : "declined");

export function createDeciding({ id, reader, sender, clock, passkey, busy, kept }: DecidingParts): Deciding {
  const newest = createNewest(reader.again(getSigningRequest, { query: { id } }), clock);
  const state = createWatched<DecidingState>({
    request: newest.state().data,
    problem: null,
    others: newest.state().data?.others ?? null,
    draft: draftOf(kept.read()),
    doing: null,
    unsure: false,
    fault: null,
    answered: null,
  });
  const set = (more: Partial<DecidingState>) => state.set({ ...state.get(), ...more });

  newest.watch(() => {
    const { data, problem } = newest.state();
    const { doing, unsure, others, request: was } = state.get();
    // It was answered, here or elsewhere, or what was signed has run: later than anything was sent.
    if (was !== null && data !== null && standsAs(was) !== standsAs(data)) happened();
    // Found, in the same step: whoever draws it never sees it as answered by somebody else.
    const isFound = unsure && doing !== null && data !== null && endsAs(doing, data);
    set({ request: data, problem, others: data?.others ?? others, ...(isFound ? over(doing) : {}) });
  });

  /** What was typed goes with the answer it was typed for. */
  function over(deed: Deed): Partial<DecidingState> {
    kept.write(null);
    return { doing: null, unsure: false, answered: deed, draft: NOTHING };
  }

  function begins(deed: Deed): void {
    set({ doing: deed, unsure: false, fault: null });
  }

  async function settle(deed: Deed, answer: Answer<Signoff> | { ok: false; problem: WhyNot }): Promise<void> {
    if (answer.ok) {
      // Said before it is taken, for the same reason.
      set(over(deed));
      return newest.took(answer.data);
    }
    const { problem: why } = answer;
    if (why.kind !== "unreached") {
      set({ doing: null, fault: { deed, why } });
      // A refusal says that the request is no longer what is shown.
      if (why.kind === "refused") await newest.wake();
      return;
    }
    // No answer to a yes is not a no: it is looked for, never sent again.
    set({ unsure: true });
    const now = await newest.sure();
    if (state.get().answered !== null) return;
    set({ doing: null, unsure: false, fault: now?.state === "open" ? { deed, why: NOT_ARRIVED } : null });
  }

  /** The request, where it can be answered and no answer is on its way. */
  function open(): Signoff | null {
    const { request, doing } = state.get();
    return doing === null && request?.state === "open" ? request : null;
  }

  return {
    state: state.get,
    watch: state.watch,
    start: newest.start,
    stop: newest.stop,
    wake: newest.wake,
    write(way, text) {
      const draft = written(state.get().draft, way, text);
      kept.write(textOf(draft));
      set({ draft });
    },
    async sign() {
      const ask = open()?.ask ?? null;
      if (ask === null) return;
      const signing = createSigning<Signoff>({ passkey, busy, send: (signed) => sender.send(postSigningSign, signed) });
      // Asked before anything else is done: a browser takes it only inside the tap.
      const asked = signing.sign(ask);
      begins(SIGN);
      await asked;
      const now = signing.state();
      if (now.step === "signed") await settle(SIGN, { ok: true, data: now.data });
      if (now.step === "not-signed") await settle(SIGN, { ok: false, problem: now.why });
    },
    async decline(way) {
      if (open() === null) return;
      const deed: Deed = { what: "decline", way };
      begins(deed);
      await settle(deed, await sender.send(postSigningDecline, { request: id, note: saidIn(state.get().draft, way), way }));
    },
    forgive: () => set({ fault: null }),
  };
}
