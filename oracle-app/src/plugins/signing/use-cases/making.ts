import { type Making as From, type NewKey, type Signers, postSigningSignersAdd, postSigningSignersBegin } from "../entities/contract";
import { newcomerIn } from "../entities/keys";
import {
  type Attestation,
  type Busy,
  type Cancel,
  type Clock,
  type Kept,
  type Passkey,
  type PasskeyFault,
  type Problem,
  type Sender,
  createWatched,
} from "../../../sdk/use-cases";
import type { WhyNot } from "./deciding";
import { NOT_ARRIVED, type Newest, TRY } from "./newest";

/** As long as a browser may take over the finger or the face, in milliseconds. */
const PATIENCE = 120_000;
/** How long what a passkey is made from is held, at most and at least, whatever the two clocks say. */
const [MOST, LEAST] = [120_000, 20_000];

export interface MakingState {
  /** `preparing`: the Mac has not said yet from what. `made`: it waits for a yes and signs nothing. */
  readonly step: "preparing" | "ready" | "asking" | "sending" | "made";
  /** Null until somebody typed one. */
  readonly name: string | null;
  /** Why it cannot be prepared. */
  readonly unprepared: Problem | null;
  /** Why there is none. */
  readonly fault: WhyNot | null;
  /** It was made and nobody answered: it is being looked for. */
  readonly unsure: boolean;
  /** The new one, as it waits. */
  readonly made: NewKey | null;
}

/** A passkey made on this device. The browser makes one only inside the tap, so what it needs is there before it. */
export interface MakingAPasskey {
  state(): MakingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): void;
  write(name: string): void;
  /** Call it from the tap itself. */
  make(name: string): Promise<void>;
}

export interface MakingParts {
  readonly signers: Newest<Signers>;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "create">;
  readonly busy: Busy;
  readonly kept: Kept;
}

export function createMaking({ signers, sender, clock, passkey, busy, kept }: MakingParts): MakingAPasskey {
  const state = createWatched<MakingState>({
    step: "preparing",
    name: kept.read(),
    unprepared: null,
    fault: null,
    unsure: false,
    made: null,
  });
  const set = (more: Partial<MakingState>) => state.set({ ...state.get(), ...more });
  let from: From | null = null;
  /** When what is held is too old, in this device's time. */
  let until = 0;
  let next: Cancel | null = null;
  /** Counts the beginnings: an answer to an older one is not taken. */
  let count = 0;
  let running = false;

  async function begin(): Promise<void> {
    // The sheet may be gone before the browser has said yes or no.
    if (!running) return;
    next?.();
    count += 1;
    const mine = count;
    from = null;
    set({ step: "preparing" });
    const answer = await sender.send(postSigningSignersBegin, null);
    if (mine !== count) return;
    if (!answer.ok) {
      set({ unprepared: answer.problem });
      if (answer.problem.kind !== "refused") next = clock.after(TRY, () => void begin());
      return;
    }
    // Whether the new one arrived is told by who waited before it, and inside the tap it is too late to ask.
    if (!signers.isSaid()) await signers.sure();
    if (mine !== count) return;
    from = answer.data;
    const left = from.expires * 1000 - clock.now() - PATIENCE;
    const hold = Math.max(LEAST, Math.min(left, MOST));
    until = clock.now() + hold;
    next = clock.after(hold, () => void begin());
    set({ step: "ready", unprepared: null });
  }

  function made(key: NewKey | null): void {
    kept.write(null);
    set({ step: "made", made: key, unsure: false });
  }

  /** What the browser made goes to the Mac, which keeps it until somebody says yes. */
  async function add(given: Attestation, challenge_id: string, name: string): Promise<void> {
    set({ step: "sending" });
    const before = signers.state().data?.waiting.map(({ pending }) => pending) ?? [];
    const answer = await sender.send(postSigningSignersAdd, { challenge_id, name, ...given });
    if (answer.ok) {
      signers.took(answer.data);
      return made(newcomerIn(answer.data.waiting, before));
    }
    let why: WhyNot = answer.problem;
    if (why.kind === "unreached") {
      set({ unsure: true });
      const found = newcomerIn((await signers.sure())?.waiting ?? [], before);
      if (found !== null) return made(found);
      why = NOT_ARRIVED;
    }
    set({ fault: why, unsure: false });
    await begin();
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      running = true;
      void begin();
    },
    stop() {
      running = false;
      next?.();
      count += 1;
    },
    wake() {
      if (state.get().step === "ready" && clock.now() >= until) void begin();
    },
    write(name) {
      kept.write(name === "" ? null : name);
      set({ name });
    },
    async make(typed) {
      const name = typed.trim();
      if (state.get().step !== "ready" || from === null || name === "") return;
      const { challenge_id, challenge, rp_id, user_id } = from;
      // Asked before anything is waited for: a browser makes one only inside the tap.
      const asked = passkey.create({ challenge, rp_id, user_id, name }).catch((): PasskeyFault => "failed");
      next?.();
      const release = busy.hold();
      set({ step: "asking", fault: null });
      try {
        const given = await asked;
        if (typeof given !== "string") return await add(given, challenge_id, name);
        set({ fault: { kind: given } });
        await begin();
      } finally {
        release();
      }
    },
  };
}
