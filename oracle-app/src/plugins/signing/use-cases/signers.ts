import { type NewKey, type Signers, type SigningKey, getSigningSigners, postSigningSignersApprove, postSigningSignersRefuse } from "../entities/contract";
import { signsNow } from "../entities/keys";
import {
  type Answer,
  type Busy,
  type Cancel,
  type Clock,
  type KeepingReader,
  type Passkey,
  type Sender,
  createSigning,
  createWatched,
} from "../../../sdk/use-cases";
import type { WhyNot } from "./deciding";
import { NOT_ARRIVED, NOT_LOOKED, type Newest, type NotLooked, createNewest } from "./newest";

/** Who can sign, read again and again, for all that this screen does with it. */
export const createSignersRead = (reader: KeepingReader, clock: Clock): Newest<Signers> =>
  createNewest(reader.again(getSigningSigners), clock);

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
  readonly fault: { readonly pending: string; readonly why: WhyNot | NotLooked } | null;
  /** What was done last. */
  readonly last: Said | null;
}

/**
 * The passkeys that wait for a yes, and the user's word to each. None goes out before the Mac has
 * said the list since it was opened: what came of it is told by who could sign before (DEC_ADR_050_D10).
 */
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

  signers.watch(() => {
    if (signers.isSaid() && state.get().fault?.why.kind === "not-looked") set({ fault: null });
  });

  async function settle(said: Said, before: readonly SigningKey[], answer: Answer<Signers> | { ok: false; problem: WhyNot }): Promise<void> {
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
    const now = await signers.sure();
    const waits = now?.waiting.some((one) => one.pending === pending) ?? false;
    // It waits no more: where it signs now that was a yes, and else somebody's no.
    const isDone = now !== null && !waits && signsNow(said.key, now.keys, before) === (said.what === "approve");
    set({ doing: null, unsure: false, fault: waits ? { pending, why: NOT_ARRIVED } : null, last: isDone ? said : state.get().last });
  }

  const begins = (doing: Said) => set({ doing, fault: null, last: null });

  /** Who can sign, as it stands before something is sent: a look meanwhile may have what came of it already. */
  const keysNow = () => signers.state().data?.keys ?? [];

  /** Whether a word to this one may go out now. Where it may not yet, that is said. */
  function isFree({ pending }: NewKey): boolean {
    if (state.get().doing !== null) return false;
    if (!signers.isSaid()) set({ fault: { pending, why: NOT_LOOKED } });
    return signers.isSaid();
  }

  return {
    state: state.get,
    watch: state.watch,
    async approve(key) {
      if (key.ask === null || !isFree(key)) return;
      const said: Said = { what: "approve", key };
      const signing = createSigning<Signers>({ passkey, busy, send: (signed) => sender.send(postSigningSignersApprove, signed) });
      const asked = signing.sign(key.ask);
      const before = keysNow();
      begins(said);
      await asked;
      const now = signing.state();
      if (now.step === "signed") await settle(said, before, { ok: true, data: now.data });
      if (now.step === "not-signed") await settle(said, before, { ok: false, problem: now.why });
    },
    async refuse(key) {
      if (!isFree(key)) return;
      const said: Said = { what: "refuse", key };
      const before = keysNow();
      begins(said);
      await settle(said, before, await sender.send(postSigningSignersRefuse, { pending: key.pending }));
    },
  };
}
