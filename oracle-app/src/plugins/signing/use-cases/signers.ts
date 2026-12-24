import { type NewKey, type Signers, getSigningSigners, postSigningSignersApprove, postSigningSignersRefuse } from "../entities/contract";
import {
  type Answer,
  type Busy,
  type Cancel,
  type Clock,
  type Passkey,
  type Reader,
  type Sender,
  createSigning,
  createWatched,
} from "../../../sdk/use-cases";
import type { WhyNot } from "./deciding";
import { NOT_ARRIVED, type Newest, createNewest } from "./newest";

/** Who can sign, read again and again, for all that this screen does with it. */
export const createSignersRead = (reader: Reader, clock: Clock): Newest<Signers> =>
  createNewest(() => reader.read(getSigningSigners), clock);

/** What was said to one that waits: a yes, or "It is not mine". */
export interface Said {
  readonly what: "approve" | "refuse";
  readonly key: NewKey;
}

export interface KeyRingState {
  readonly doing: Said | null;
  /** It was sent and nobody answered: it is being looked for. */
  readonly unsure: boolean;
  /** Why the last came to nothing, and which one it was about. */
  readonly fault: { readonly pending: string; readonly why: WhyNot } | null;
  /** What was done last. */
  readonly last: Said | null;
}

/** The passkeys that wait for a yes, and the user's word to each. */
export interface KeyRing {
  state(): KeyRingState;
  watch(changed: () => void): Cancel;
  /** Call it from the tap itself. */
  approve(key: NewKey): Promise<void>;
  /** It goes at once, and no passkey is asked. */
  refuse(key: NewKey): Promise<void>;
}

export interface KeyRingParts {
  readonly signers: Newest<Signers>;
  readonly sender: Sender;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
}

export function createKeyRing({ signers, sender, passkey, busy }: KeyRingParts): KeyRing {
  const state = createWatched<KeyRingState>({ doing: null, unsure: false, fault: null, last: null });
  const set = (more: Partial<KeyRingState>) => state.set({ ...state.get(), ...more });

  async function settle(said: Said, answer: Answer<Signers> | { ok: false; problem: WhyNot }): Promise<void> {
    if (answer.ok) {
      signers.took(answer.data);
      return set({ doing: null, last: said });
    }
    const { pending } = said.key;
    const { problem: why } = answer;
    if (why.kind !== "unreached") {
      set({ doing: null, fault: { pending, why } });
      if (why.kind === "refused") await signers.wake();
      return;
    }
    set({ unsure: true });
    const before = signers.state().data?.keys.length ?? 0;
    const now = await signers.sure();
    const waits = now?.waiting.some((one) => one.pending === pending) ?? false;
    // Gone, and one more can sign: that was this yes. Gone alone, it was somebody's no.
    const isDone = now !== null && !waits && (said.what === "refuse" || now.keys.length > before);
    set({ doing: null, unsure: false, fault: waits ? { pending, why: NOT_ARRIVED } : null, last: isDone ? said : state.get().last });
  }

  const begins = (doing: Said) => set({ doing, fault: null, last: null });

  return {
    state: state.get,
    watch: state.watch,
    async approve(key) {
      if (state.get().doing !== null || key.ask === null) return;
      const said: Said = { what: "approve", key };
      const signing = createSigning<Signers>({ passkey, busy, send: (signed) => sender.send(postSigningSignersApprove, signed) });
      const asked = signing.sign(key.ask);
      begins(said);
      await asked;
      const now = signing.state();
      if (now.step === "signed") await settle(said, { ok: true, data: now.data });
      if (now.step === "not-signed") await settle(said, { ok: false, problem: now.why });
    },
    async refuse(key) {
      if (state.get().doing !== null) return;
      const said: Said = { what: "refuse", key };
      begins(said);
      await settle(said, await sender.send(postSigningSignersRefuse, { pending: key.pending }));
    },
  };
}
