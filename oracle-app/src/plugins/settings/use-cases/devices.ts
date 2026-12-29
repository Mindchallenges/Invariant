import {
  type PermissionAsked,
  type Devices as Trusted,
  getDevices,
  getDevicesPermission,
  postDevicesPermissionRemove,
} from "../entities/contract";
import {
  type Busy,
  type Cancel,
  type Clock,
  type KeepingReader,
  type Problem,
  type Sender,
  createPoll,
  createWatched,
} from "../../../sdk/use-cases";

/** Milliseconds between two tries where nobody answers. */
const TRY = 5000;

/** One permission that may be taken back, from its tap to its end. */
export interface TakingBack {
  /** As the Mac asks about it, with what lets it be taken back once; null until it does. */
  readonly asked: PermissionAsked | null;
  readonly sending: boolean;
  /** Why it could not be asked about just now. It is tried again by itself. */
  readonly problem: Problem | null;
  /** Why the yes came to nothing. It can be given again. */
  readonly why: Problem | null;
  /** `gone`: it was not there any more, and the agent asks already. */
  readonly end: { readonly step: "removed" } | { readonly step: "gone"; readonly says: string } | null;
}

export interface DevicesState {
  /** As the Mac last said it; null before that. */
  readonly data: Trusted | null;
  readonly problem: Problem | null;
  readonly back: TakingBack | null;
}

/** The trusted devices with what was always allowed from one, and taking one of those back. */
export interface Devices {
  state(): DevicesState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** Asks about one permission. Its question ends the one before it. */
  ask(id: string): void;
  /** The yes. */
  takeBack(): Promise<void>;
  /** Puts the question away. */
  leave(): void;
}

export interface DevicesParts {
  readonly reader: KeepingReader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly busy: Busy;
}

const ASKING: TakingBack = { asked: null, sending: false, problem: null, why: null, end: null };

const isGone = (problem: Problem) => problem.kind === "refused" && problem.status === 404;

export function createDevices({ reader, sender, clock, busy }: DevicesParts): Devices {
  /** Counts what was taken back: a look from before it would show it still. */
  let taken = 0;
  const trusted = reader.again(getDevices);
  const look = async () => {
    for (;;) {
      const before = taken;
      const answer = await trusted.ask();
      if (before === taken) return answer;
    }
  };
  const poll = createPoll({ ask: look, last: trusted.last }, clock);
  const state = createWatched<DevicesState>({ data: poll.state().data, problem: null, back: null });
  const set = (more: Partial<DevicesState>) => state.set({ ...state.get(), ...more });
  /** What the poll said last. Something else that stands there came as an answer, and is newer. */
  let { data: read } = poll.state();
  poll.watch(() => {
    const { data, problem } = poll.state();
    const { data: stands } = state.get();
    set({ data: problem === null || stands === read ? data : stands, problem });
    read = data;
  });

  /** Counts the questions: an answer about one that was put away changes nothing. */
  let asks = 0;
  let next: Cancel | null = null;
  const become = (more: Partial<TakingBack>) => {
    const { back } = state.get();
    if (back !== null) set({ back: { ...back, ...more } });
  };

  async function question(id: string, mine: number): Promise<void> {
    const answer = await reader.read(getDevicesPermission, { query: { id } });
    if (mine !== asks) return;
    if (answer.ok) return become({ asked: answer.data, problem: null });
    const { problem } = answer;
    if (problem.kind === "refused" && isGone(problem)) return become({ end: { step: "gone", says: problem.says } });
    become({ problem });
    next = clock.after(TRY, () => void question(id, mine));
  }

  function begin(id: string, back: TakingBack): void {
    asks += 1;
    next?.();
    next = null;
    set({ back });
    void question(id, asks);
  }

  return {
    state: state.get,
    watch: state.watch,
    start: poll.start,
    stop() {
      asks += 1;
      next?.();
      poll.stop();
    },
    wake: poll.wake,
    ask: (id) => begin(id, ASKING),
    async takeBack() {
      const { back } = state.get();
      if (back === null || back.asked === null || back.sending) return;
      const { nonce, permission: { id } } = back.asked;
      const mine = asks;
      const letGo = busy.hold();
      become({ sending: true, why: null });
      const answer = await sender.send(postDevicesPermissionRemove, { id, nonce });
      letGo();
      taken += 1;
      if (answer.ok) set({ data: answer.data });
      else void poll.wake();
      if (mine !== asks) return;
      if (answer.ok) return become({ sending: false, end: { step: "removed" } });
      const { problem } = answer;
      if (problem.kind === "refused" && isGone(problem)) return become({ sending: false, end: { step: "gone", says: problem.says } });
      // What it was asked with is used up, or may be: the next yes needs a new one.
      begin(id, { ...ASKING, why: problem });
    },
    leave() {
      asks += 1;
      next?.();
      set({ back: null });
    },
  };
}
