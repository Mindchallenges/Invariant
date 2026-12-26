"use client";

import { useState, useSyncExternalStore } from "react";
import { createKept, useAfterAction, useBusy, useHost, usePoll, useRunning, useSender } from "../../../sdk";
import { browserSight } from "../adapters/sight";
import type { Action } from "../entities/contract";
import { type Mine, isGoing } from "../entities/mine";
import { CONVERSATION } from "../entities/task";
import { type Allowing, type AllowingState, createAllowing } from "../use-cases/allowing";
import { type Exchanges, createExchanges } from "../use-cases/exchange";
import { createHanding } from "../use-cases/handing";
import { createLeftovers } from "../use-cases/leftovers";
import { type Presence, createPresence } from "../use-cases/presence";
import { type Talking, type TalkingState, createTalking } from "../use-cases/talking";
import { type Telling, type TellingState, createTelling } from "../use-cases/telling";

/** What goes from a task's screen to its conversation's: it outlives the one, and no reload. */
const HANDING = createHanding();

/** What all of one screen shares: whether somebody looks at it, and its conversations. Whatever on it reads or sends goes through these. */
export interface Shared {
  readonly presence: Presence;
  readonly exchanges: Exchanges;
}

export function useShared(): Shared {
  const { reader, clock } = useHost();
  const sender = useSender();
  const [shared] = useState(() => {
    const presence = createPresence({ sight: browserSight, clock });
    return { presence, exchanges: createExchanges({ reader, sender, clock, presence }) };
  });
  // First of all, so that what is started after it knows whether somebody looks.
  useRunning(shared.presence);
  return shared;
}

/** Opens the conversation with what was just sent there. */
export function useGoingAlong(): (mine: Mine) => void {
  const { navigation } = useHost();
  return (mine) => {
    HANDING.give(mine);
    navigation.go(CONVERSATION, { of: mine.sent.of });
  };
}

/** One task with what is told its agent: every port gets its adapter here. */
export function useTelling(key: string, { exchanges, presence }: Shared, onTold: (mine: Mine) => void): { readonly telling: Telling; readonly state: TellingState } {
  const { reader, clock } = useHost();
  const [telling] = useState(() => createTelling({ key, reader, clock, exchanges, presence, onTold, onLetGo: HANDING.drop, kept: createKept(`oracle.task.${key}`) }));
  useRunning(telling);
  useAfterAction(() => void telling.wake());
  const state = useSyncExternalStore(telling.watch, telling.state, telling.state);
  useBusy(state.doing !== null || state.undoing);
  return { telling, state };
}

/** What outlived its task. It is looked at again as soon as an action is over. */
export function useLeftBehind() {
  const { reader, clock } = useHost();
  const [{ presence, left }] = useState(() => {
    const made = createPresence({ sight: browserSight, clock });
    return { presence: made, left: createLeftovers({ reader, clock, presence: made }) };
  });
  // First, so that the reading knows whether somebody looks.
  useRunning(presence);
  useRunning(left);
  useAfterAction(() => void left.wake());
  return usePoll(left);
}

/** One conversation put together: what is read and written there, and what is allowed. */
interface Desk {
  readonly shared: Shared;
  readonly talking: Talking;
  readonly state: TalkingState;
  readonly allowing: Allowing;
  readonly allowed: AllowingState;
}

export function useDesk(of: string): Desk {
  const { reader, clock } = useHost();
  const shared = useShared();
  const { exchanges, presence } = shared;
  const [{ talking, allowing }] = useState(() => {
    const exchange = exchanges(of);
    const made = createTalking({ of, exchange, reader, clock, presence, handing: HANDING, onLetGo: () => asks.close() });
    const asks = createAllowing({ of, reader, exchange, onSent: made.add });
    return { talking: made, allowing: asks };
  });
  useRunning(talking);
  const state = useSyncExternalStore(talking.watch, talking.state, talking.state);
  const allowed = useSyncExternalStore(allowing.watch, allowing.state, allowing.state);
  useBusy(isHalfDone(state) || allowed.step !== "none");
  return { shared, talking, state, allowing, allowed };
}

/** Something is typed, picked or being sent, which a reload of the page or another screen would lose. */
const isHalfDone = ({ draft, doing, undoing, picks, mine }: TalkingState): boolean =>
  draft !== "" ||
  doing !== null ||
  undoing !== null ||
  picks.some(({ own, choices }) => own !== "" || choices.length > 0) ||
  mine.some((one) => isGoing(one) && one.sent.state !== "queued");

/** What opens a conversation. */
export const openingOf = (of: string, words: string): Action => ({
  id: CONVERSATION,
  words,
  confirm: null,
  opens: { kind: "screen", to: CONVERSATION, query: { of } },
  note: null,
});
