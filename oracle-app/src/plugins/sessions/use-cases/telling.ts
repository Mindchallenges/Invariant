import { type Sent, type Task, getTask } from "../entities/contract";
import type { Mine } from "../entities/mine";
import { wayIn } from "../entities/task";
import { type Choice, type Told, type Typed, isSame, keepingOf, outcomeOf, textOf, textTo, written } from "../entities/told";
import { type Cancel, type Clock, type Kept, type PollState, type Problem, type Reader, createPoll, createWatched } from "../../../sdk/use-cases";
import type { Presence } from "./presence";
import { type Exchanges, type WhyNot, isFinal, isMine } from "./exchange";

/** Milliseconds between two looks at a choice that is being sent, at one that waits for the agent, and after a failure. */
const LOOK = 1000;
const LOOK_WAITING = 5000;

/** Why no more is known of one that was sent. `forgotten`: the Mac started again meanwhile. */
export type WhyLost = Problem | { readonly kind: "forgotten" };

export interface TellingState {
  readonly task: PollState<Task>;
  /** It was read before and let go, so it is read again and not opened. */
  readonly wasRead: boolean;
  readonly typed: readonly Typed[];
  /** The choice that is on its way to the Mac. */
  readonly doing: Choice | null;
  /** It was sent and nobody answered: it is being looked for. */
  readonly unsure: boolean;
  readonly fault: { readonly choice: Choice; readonly why: WhyNot } | null;
  /** The last one that was sent. */
  readonly told: Told | null;
  /** What became of that; null until the Mac has said it. */
  readonly sent: Sent | null;
  readonly lost: WhyLost | null;
  /** It was sent before the page was loaded, so no way on the screen shows it. */
  readonly isFromBefore: boolean;
  /** It is being taken back. */
  readonly undoing: boolean;
}

/**
 * One task, and what the user tells its agent: which way to take past what stops
 * it. A choice is sent once and followed until it has arrived or cannot. What is
 * typed is kept apart from what the Mac says, so nothing the Mac says touches it.
 */
export interface Telling {
  state(): TellingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  write(choice: Choice, text: string): void;
  tell(choice: Choice): Promise<void>;
  /** Takes the last one back, while that can be done. */
  undo(): Promise<void>;
}

export interface TellingParts {
  readonly key: string;
  readonly reader: Reader;
  readonly clock: Clock;
  readonly kept: Kept;
  readonly exchanges: Exchanges;
  readonly presence: Presence;
  /** It was sent: the conversation follows it from here on. */
  readonly onTold: (mine: Mine) => void;
  /** The texts were let go: whoever holds more of them lets go too. */
  readonly onLetGo: () => void;
}

export function createTelling({ key, reader, clock, kept, exchanges, presence, onTold, onLetGo }: TellingParts): Telling {
  const createReading = () => createPoll(() => reader.read(getTask, { query: { key } }), clock);
  /** It holds the task, with what the two said last, so it goes with the texts and another takes its place. */
  let poll = createReading();
  const { typed, told } = keepingOf(kept.read());
  const state = createWatched<TellingState>({
    task: poll.state(),
    wasRead: false,
    typed,
    doing: null,
    unsure: false,
    fault: null,
    told,
    sent: null,
    lost: null,
    isFromBefore: told !== null,
    undoing: false,
  });
  let isRunning = false;
  let next: Cancel | null = null;
  let leave: Cancel | null = null;

  const set = (more: Partial<TellingState>) => state.set({ ...state.get(), ...more });
  const follow = () => poll.watch(() => set({ task: poll.state() }));
  let unfollow = follow();

  function rest(): void {
    poll.stop();
    next?.();
    next = null;
  }

  function letGo(): void {
    const { task, wasRead } = state.get();
    unfollow();
    poll = createReading();
    unfollow = follow();
    set({ task: poll.state(), wasRead: wasRead || task.data !== null });
    onLetGo();
  }

  /** Nothing is looked for where nobody sees it. */
  function go(): void {
    if (!presence.isHere()) return;
    poll.start();
    const { sent } = state.get();
    if (sent === null || isOnItsWay(state.get())) void look();
  }

  function keep(): void {
    const { typed: all, told: last, sent } = state.get();
    // One that may be sent once more is over: after a reload its button says enough.
    kept.write(textOf({ typed: all, told: sent !== null && outcomeOf(sent) === "back" ? null : last }));
  }

  /** The Mac said this of what was sent. */
  function became(sent: Sent): void {
    const { told: last, sent: before, typed: all } = state.get();
    const hasArrived = outcomeOf(sent) === "arrived";
    // What was typed goes once the agent has it, and not before.
    set({ sent, undoing: false, lost: null, ...(hasArrived && last !== null ? { typed: written(all, last, "") } : {}) });
    keep();
    next?.();
    next = null;
    if (outcomeOf(sent) === "going") {
      if (isRunning && presence.isHere()) next = clock.after(sent.state === "queued" ? LOOK_WAITING : LOOK, () => void look());
    } else if (before === null || outcomeOf(before) === "going") {
      // The task is about to change, or its screen should say that it did not.
      void poll.wake();
    }
  }

  async function look(): Promise<void> {
    const { told: last } = state.get();
    if (last === null || !presence.isHere()) return;
    next?.();
    next = null;
    const answer = await exchanges(last.of).look();
    if (!isRunning || state.get().told !== last) return;
    if (!answer.ok) {
      if (isFinal(answer.problem)) lose(answer.problem);
      else if (presence.isHere()) next = clock.after(LOOK_WAITING, () => void look());
      return;
    }
    const sent = answer.data.sends.find(({ id }) => id === last.id);
    if (sent === undefined) lose({ kind: "forgotten" });
    else became(sent);
  }

  function lose(why: WhyLost): void {
    // Sent long ago, before this page was loaded: that is no news to anybody.
    if (state.get().sent === null) set({ told: null });
    else set({ lost: why, undoing: false });
    keep();
  }

  function failed(choice: Choice, why: WhyNot): void {
    set({ doing: null, unsure: false, fault: { choice, why } });
    // A refusal says that the task is no longer what is shown.
    if (why.kind === "refused") void poll.wake();
  }

  function begun({ rule, way }: Choice, title: string, { sent }: Mine): void {
    set({ doing: null, unsure: false, told: { rule, way, title, of: sent.of, id: sent.id }, sent: null, lost: null, isFromBefore: false });
    // The words are for the conversation alone.
    became({ ...sent, text: null });
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      isRunning = true;
      leave ??= presence.watch({ left: rest, letGo, back: go });
      go();
    },
    stop() {
      isRunning = false;
      leave?.();
      leave = null;
      rest();
    },
    async wake() {
      await Promise.all([poll.wake(), ...(isOnItsWay(state.get()) ? [look()] : [])]);
    },
    write(choice, text) {
      set({ typed: written(state.get().typed, choice, text) });
      keep();
    },
    async tell(choice) {
      const { task, doing, typed: all } = state.get();
      const of = task.data?.conversation ?? null;
      const way = task.data === null ? null : wayIn(task.data, choice);
      if (of === null || way === null || doing !== null || isOnItsWay(state.get())) return;
      set({ doing: choice, fault: null });
      const about = { rule: choice.rule, way: choice.way, note: null };
      const came = await exchanges(of).send(
        { kind: "message", text: textTo(all, choice).trim(), about },
        { isOver: () => !isRunning, unsure: () => set({ unsure: true }) },
      );
      if (!isMine(came)) return failed(choice, came);
      begun(choice, way.title, came);
      onTold(came);
    },
    async undo() {
      const { told: last, sent, undoing } = state.get();
      if (last === null || sent === null || sent.back === null || undoing) return;
      set({ undoing: true });
      const answer = await exchanges(last.of).undo(last.id);
      if (state.get().told !== last) return;
      if (answer.ok) return became(answer.data);
      // Too late, or nobody answered: how it stands now says which.
      set({ undoing: false });
      await look();
    },
  };
}

/** Whether the last one is still being sent, as far as the Mac says. */
export const isOnItsWay = ({ sent, lost }: Pick<TellingState, "sent" | "lost">): boolean =>
  sent !== null && lost === null && outcomeOf(sent) === "going";

/** Whether a choice is the one that was sent last. */
export const isTold = ({ told }: Pick<TellingState, "told">, choice: Choice): boolean => told !== null && isSame(told, choice);
