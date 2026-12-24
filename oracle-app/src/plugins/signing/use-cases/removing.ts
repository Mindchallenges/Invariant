import {
  type Change,
  type Signers,
  getSigningSignersRemoval,
  postSigningSignersRemovalSign,
  postSigningSignersRemovalStop,
  postSigningSignersRemove,
} from "../entities/contract";
import {
  type Answer,
  type Begins,
  type Busy,
  type Cancel,
  type ChangeState,
  type Clock,
  type Passkey,
  type Reader,
  type Sender,
  answered,
  createChange,
  failed,
  isDone,
} from "../../../sdk/use-cases";
import type { Newest } from "./newest";

/** One passkey taken away, signed with another. The change is the host's, over this feature's routes. */
export interface Removing {
  state(): ChangeState<Begins>;
  watch(changed: () => void): Cancel;
  /** Asks the Mac for it: what is to be signed has to be there before the tap that signs it. */
  start(): void;
  stop(): void;
  /** Asks for it once more, after it came to nothing. */
  again(): void;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  /** "Go back": the Mac ends it. */
  leave(): void;
}

export interface RemovingParts {
  /** The passkey to be removed. */
  readonly signer: string;
  readonly signers: Newest<Signers>;
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
}

/** There is nothing to weigh up here, so its plan is known without the Mac: this one goes, and it is signed. */
const planOf = (signer: string): Begins => ({ turn: signer, locked: true });

export function createRemoving({ signer, signers, reader, sender, clock, passkey, busy }: RemovingParts): Removing {
  /** The Mac's own name for it, once it has begun. */
  let turn: string | null = null;
  let [wanted, left] = [false, false];
  const stop = (begun: string) => sender.send(postSigningSignersRemovalStop, { turn: begun });

  const change = createChange<string, Begins>({
    steps: {
      plan: async (key) => answered(planOf(key)),
      async apply(key) {
        turn = null;
        const answer = await sender.send(postSigningSignersRemove, { signer: key });
        if (answer.ok) {
          turn = answer.data.turn;
          // Gone back from while it was on its way there.
          if (left) void stop(turn);
        }
        return answer;
      },
      // One without a turn was never seen here, so nobody can sign it: it ends on the Mac by itself.
      look: async (): Promise<Answer<Change>> =>
        turn === null
          ? failed({ kind: "refused", says: "", status: 404 })
          : reader.read(getSigningSignersRemoval, { query: { turn } }),
      sign: (signed) => sender.send(postSigningSignersRemovalSign, signed),
      decline: async () => (turn === null ? answered(null) : stop(turn)),
    },
    clock,
    passkey,
    busy,
    before: null,
  });

  let wasDone = false;
  change.watch(() => {
    const { plan, run, change: now } = change.state();
    if (wanted && plan !== null && run === null) {
      wanted = false;
      void change.apply();
    }
    if (isDone(now) && !wasDone) {
      wasDone = true;
      void signers.sure();
    }
  });

  function begin(): void {
    wanted = true;
    change.plan(signer);
  }

  return {
    state: change.state,
    watch: change.watch,
    start() {
      change.start();
      begin();
    },
    stop: change.stop,
    again: begin,
    sign: change.sign,
    leave() {
      left = true;
      change.leave();
    },
  };
}
