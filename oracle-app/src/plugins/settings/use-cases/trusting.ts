import { type DeviceCode, type DevicePlanning, getDevicesCode, postDevicesCodeStop, postDevicesPlan } from "../entities/contract";
import {
  type Busy,
  type Cancel,
  type ChangeState,
  type Clock,
  type Passkey,
  type Poll,
  type Problem,
  type Reader,
  type Sender,
  createChange,
  createPoll,
  createWatched,
  isDone,
} from "../../../sdk/use-cases";
import { stepsAfter } from "./steps";

export interface TrustingState extends ChangeState {
  /** The code once it is made. It is here and in nothing that is kept. */
  readonly code: DeviceCode | null;
  /** Why it could not be looked at just now, or not be stopped. */
  readonly problem: Problem | null;
  readonly fault: Problem | null;
  readonly stopping: boolean;
  /** What the Mac says where it does not know the code any more. */
  readonly lost: string | null;
}

/** One device more, on the word of a passkey, and its code until that is used or over. */
export interface Trusting {
  state(): TrustingState;
  watch(changed: () => void): Cancel;
  /** Asks the Mac for it: what is to be signed has to be there before the tap that signs it. */
  start(): void;
  stop(): void;
  /** Asks for it once more, after it came to nothing. */
  again(): void;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  /** "Stop, trust nothing". */
  end(): Promise<void>;
  /** Puts it away, the code too. One that is open ends by itself. */
  leave(): void;
}

export interface TrustingParts {
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  /** A device more is trusted: what lists them should look again. */
  readonly onChanged: () => void;
}

const WANTED: DevicePlanning = { act: "trust", device: null };
const NO_CODE = { code: null, problem: null, fault: null, stopping: false, lost: null } as const;

export function createTrusting({ reader, sender, clock, passkey, busy, onChanged }: TrustingParts): Trusting {
  const change = createChange<DevicePlanning>({
    steps: { plan: (wanted) => sender.send(postDevicesPlan, wanted, { changes: [] }), ...stepsAfter(reader, sender) },
    clock,
    passkey,
    busy,
    // Loaded again, the page knows of no code, and trusting begins anew.
    before: null,
  });
  const state = createWatched<TrustingState>({ ...change.state(), ...NO_CODE });
  const set = (more: Partial<TrustingState>) => state.set({ ...state.get(), ...more });

  let looking: Poll<DeviceCode> | null = null;
  /** Begun by opening the sheet, and by nothing that comes of it: a tap asks again. */
  let isWanted = false;

  function know(code: DeviceCode): void {
    set({ code, problem: null, fault: null });
    if (code.state === "open") return;
    looking?.stop();
    onChanged();
  }

  function look(turn: string): void {
    const poll = createPoll(() => reader.read(getDevicesCode, { query: { turn } }), clock);
    looking = poll;
    poll.watch(() => {
      // Over is over, whatever was on its way before that.
      if (looking !== poll || state.get().lost !== null || (state.get().code?.state ?? "open") !== "open") return;
      const { data, problem } = poll.state();
      if (problem === null) return data === null ? undefined : know(data);
      if (problem.kind !== "refused" || problem.status !== 404) return set({ problem });
      poll.stop();
      set({ code: null, problem: null, lost: problem.says });
    });
    poll.start();
  }

  change.watch(() => {
    const was = state.get();
    const now = change.state();
    set(now);
    if (isWanted && now.plan !== null && now.run === null) {
      isWanted = false;
      // Where no passkey can be asked for there is nothing to begin.
      if (now.plan.signing?.can === true && passkey.can()) void change.apply();
    }
    if (isDone(now.change) && !isDone(was.change) && now.run?.turn) look(now.run.turn);
  });

  return {
    state: state.get,
    watch: state.watch,
    start() {
      change.start();
      isWanted = true;
      change.plan(WANTED);
    },
    stop() {
      looking?.stop();
      change.stop();
    },
    again: () => void change.apply(),
    sign: change.sign,
    async end() {
      const { run, code, stopping } = state.get();
      if (run === null || run.turn === null || code?.state !== "open" || stopping) return;
      set({ stopping: true, fault: null });
      const answer = await sender.send(postDevicesCodeStop, { turn: run.turn });
      // Put away meanwhile, or known to be over by a look.
      if (state.get().code?.state !== "open") return set({ stopping: false });
      if (answer.ok) know(answer.data);
      else if (answer.problem.kind === "refused" && answer.problem.status === 404) {
        looking?.stop();
        set({ code: null, lost: answer.problem.says });
      } else set({ fault: answer.problem });
      set({ stopping: false });
    },
    leave() {
      looking?.stop();
      looking = null;
      change.leave();
      set(NO_CODE);
    },
  };
}
