import { type Asked, type Choice, getConversationChoice } from "../entities/contract";
import type { Mine } from "../entities/mine";
import { type Cancel, type Reader, createWatched } from "../../../sdk/use-cases";
import { type Exchange, type WhyNot, isMine } from "./exchange";

/** One choice of a permission: asked about, and only then given. */
export type AllowingState =
  | { readonly step: "none" }
  | { readonly step: "asking"; readonly choice: Choice }
  | { readonly step: "asked" | "sending"; readonly choice: Choice; readonly asked: Asked; readonly unsure: boolean }
  | { readonly step: "stopped"; readonly choice: Choice; readonly why: WhyNot };

export interface Allowing {
  state(): AllowingState;
  watch(changed: () => void): Cancel;
  /** Asks the Mac what this choice would do. */
  ask(choice: Choice): Promise<void>;
  askAgain(): Promise<void>;
  /** The yes to what was shown. */
  allow(): Promise<void>;
  close(): void;
}

export interface AllowingParts {
  readonly of: string;
  readonly reader: Reader;
  readonly exchange: Exchange;
  readonly onSent: (mine: Mine) => void;
}

const NONE: AllowingState = { step: "none" };

export function createAllowing({ of, reader, exchange, onSent }: AllowingParts): Allowing {
  const state = createWatched<AllowingState>(NONE);

  async function ask(choice: Choice): Promise<void> {
    const asking: AllowingState = { step: "asking", choice };
    state.set(asking);
    const answer = await reader.read(getConversationChoice, { query: { of, choice: String(choice.number) } });
    // Closed meanwhile, or asked about another one.
    if (state.get() !== asking) return;
    state.set(answer.ok ? { step: "asked", choice, asked: answer.data, unsure: false } : { step: "stopped", choice, why: answer.problem });
  }

  return {
    state: state.get,
    watch: state.watch,
    ask,
    async askAgain() {
      const now = state.get();
      if (now.step === "asked" || now.step === "stopped") await ask(now.choice);
    },
    async allow() {
      const now = state.get();
      if (now.step !== "asked") return;
      const { choice, asked } = now;
      const isThis = () => {
        const later = state.get();
        return later.step === "sending" && later.asked === asked;
      };
      state.set({ step: "sending", choice, asked, unsure: false });
      const came = await exchange.send(
        { kind: "permission", choice: choice.number, turn: asked.turn, words: choice.says },
        { isOver: () => !isThis(), unsure: () => state.set({ step: "sending", choice, asked, unsure: true }) },
      );
      if (isMine(came)) onSent(came);
      if (isThis()) state.set(isMine(came) ? NONE : { step: "stopped", choice, why: came });
    },
    close: () => state.set(NONE),
  };
}
