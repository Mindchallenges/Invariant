import type { Answer, Problem } from "../entities/answer";
import type { PasskeyAsk, PasskeyFault, Signed } from "../entities/passkey";
import type { Busy } from "./busy";
import type { Cancel, Passkey } from "./ports";
import { createWatched } from "./watched";

export type SignState<T> =
  | { readonly step: "ready" | "asking" | "sending" }
  | { readonly step: "signed"; readonly data: T }
  | { readonly step: "not-signed"; readonly why: Problem | { readonly kind: PasskeyFault } };

/** One thing to sign: the passkey is asked, and what it gives is sent. */
export interface Signing<T> {
  state(): SignState<T>;
  watch(changed: () => void): Cancel;
  /** Call it from the tap itself, with the question already there. */
  sign(ask: PasskeyAsk): Promise<void>;
}

export interface SigningParts<T> {
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  /** Which route takes the signature is the caller's to know. */
  readonly send: (signed: Signed) => Promise<Answer<T>>;
}

export function createSigning<T>({ passkey, busy, send }: SigningParts<T>): Signing<T> {
  const state = createWatched<SignState<T>>({ step: "ready" });

  async function sign(ask: PasskeyAsk): Promise<void> {
    const { step } = state.get();
    if (step === "asking" || step === "sending" || step === "signed") return;
    if (!passkey.can()) return state.set({ step: "not-signed", why: { kind: "unavailable" } });
    // Asked before anything is waited for: a browser takes it only inside the tap.
    const given = passkey.assert(ask).catch((): PasskeyFault => "failed");
    const release = busy.hold();
    state.set({ step: "asking" });
    try {
      const assertion = await given;
      if (typeof assertion === "string") {
        return state.set({ step: "not-signed", why: { kind: assertion } });
      }
      state.set({ step: "sending" });
      const answer = await send({ request: ask.request, ...assertion });
      state.set(answer.ok ? { step: "signed", data: answer.data } : { step: "not-signed", why: answer.problem });
    } finally {
      release();
    }
  }

  return { state: state.get, watch: state.watch, sign };
}
