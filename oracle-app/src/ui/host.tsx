"use client";

import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useReducer, useState, useSyncExternalStore } from "react";
import type { Answer } from "../entities/answer";
import { UNREAD, type PollState } from "../entities/poll";
import type { ActionState, Actions } from "../use-cases/action";
import type { Busy } from "../use-cases/busy";
import type { Places } from "../use-cases/places";
import { type Poll, createPoll } from "../use-cases/poll";
import type { Address, Cancel, Clock, Files, Here, KeepingReader, Navigation, Passkey, Repeated, Sender } from "../use-cases/ports";
import type { DocumentBlock, ProjectSheet } from "../sdk/plugin";

/** What the host lends a screen that reads. */
export interface HostPorts {
  readonly reader: KeepingReader;
  readonly files: Files;
  readonly clock: Clock;
  readonly navigation: Navigation;
  readonly busy: Busy;
}

/** What the plug-ins this app was built with contribute, for a screen of any of them. */
export interface Installed {
  /** The paths of their screens. */
  readonly screens: readonly string[];
  readonly documentBlocks: readonly DocumentBlock[];
  readonly projectSheets: readonly ProjectSheet[];
}

/** All of it. The composition root fills it in; a screen gets each by its own hook. */
export interface Host extends HostPorts {
  readonly sender: Sender;
  readonly passkey: Passkey;
  readonly address: Address;
  readonly here: Here;
  readonly actions: Actions;
  /** The places for drawings' frames, shared by the whole page. */
  readonly drawings: Places;
  readonly installed: Installed;
  /** Calls back when somebody looks at the page again, or the network is back. */
  readonly onReturn: (back: () => void) => Cancel;
}

const Lent = createContext<Host | null>(null);

export const HostProvider = Lent.Provider;

function useLent(): Host {
  const host = useContext(Lent);
  if (host === null) throw new Error("no host around this screen");
  return host;
}

export const useHost = (): HostPorts => useLent();

/** For a screen that changes something by itself. An action goes through `useActions`. */
export const useSender = (): Sender => useLent().sender;

export const usePasskey = (): Passkey => useLent().passkey;

/** To ask for an action. The host shows what it would do, and how it went. */
export const useActions = (): Actions => useLent().actions;

export const useDrawings = (): Places => useLent().drawings;

export const useInstalled = (): Installed => useLent().installed;

/** Whether a screen is there. The feature that has it may have been left out. */
export const useHasScreen = (screen: string): boolean => useInstalled().screens.includes(screen);

/** To move about the screen that is open. What it shows then is in `useQuery`. */
export const useHere = (): Here => useLent().here;

const AtPath = createContext<string | null>(null);

/** Tells a screen its own path. Whoever draws the screen puts it around it. */
export const ScreenPath = AtPath.Provider;

/**
 * The query of the address, for the screen that asks; null while the address is not
 * this screen's, and until the page runs in a browser.
 */
export function useQuery(): Readonly<Record<string, string>> | null {
  const { address } = useLent();
  const path = useContext(AtPath);
  if (path === null) throw new Error("no path around this screen");
  const read = useCallback(() => address.query(path), [address, path]);
  const query = useSyncExternalStore(address.watch, read, () => null);
  const [, drawAgain] = useReducer((times: number) => times + 1, 0);
  // A new screen draws before the frame has told the address of it, and React looks for what
  // it missed only once the browser has painted. This looks before, so that null is never seen.
  useLayoutEffect(() => {
    if (read() !== query) drawAgain();
  }, [read, query]);
  return query;
}

const NONE: ActionState = { step: "none" };

/** How the action that was asked for stands. */
export function useActionState(): ActionState {
  const { actions } = useLent();
  return useSyncExternalStore(actions.watch, actions.state, () => NONE);
}

/** Keeps the app from loading itself again for as long as `on` is true. */
export function useBusy(on: boolean): void {
  const { busy } = useHost();
  useEffect(() => (on ? busy.hold() : undefined), [busy, on]);
}

/** The state of a poll, drawn again on every change. */
export function usePoll<T>(poll: Pick<Poll<T>, "state" | "watch">): PollState<T> {
  return useSyncExternalStore(poll.watch, poll.state, () => UNREAD);
}

/** What reads by itself, or follows something, from its start to its stop. */
export interface Runs {
  start(): void;
  stop(): void;
  /** Look now: somebody is back who has not seen the page for a while. Left out by what looks by itself. */
  wake?(): unknown;
}

/**
 * Runs it for as long as the screen is there, and wakes it when the page is looked at again.
 * It begins before the browser paints: what a screen is first drawn from may be old, and the
 * header is to say so with that drawing.
 */
export function useRunning(runs: Runs): void {
  const { onReturn } = useLent();
  useLayoutEffect(() => {
    runs.start();
    const leave = onReturn(() => void runs.wake?.());
    return () => {
      leave();
      runs.stop();
    };
  }, [runs, onReturn]);
}

/**
 * Reads again and again for as long as the screen is there, best with `reader.again`, so that it is
 * drawn at once the next time. What is read is settled at its first drawing.
 */
export function usePolled<T>(read: Repeated<T> | (() => Promise<Answer<T>>)): PollState<T> {
  const { clock } = useLent();
  const [poll] = useState(() => createPoll(read, clock));
  useRunning(poll);
  return usePoll(poll);
}

const NEVER_CHANGES = () => () => undefined;

/** The time, by default once a second; 0 until the page runs in a browser. */
export function useNow(clock: Clock, every = 1000): number {
  // An exported page is drawn once more as it was exported, and knows no time there either. Any
  // other screen knows it in its first drawing, or all that hangs on it would be drawn twice.
  const runs = useSyncExternalStore(NEVER_CHANGES, () => true, () => false);
  const [now, setNow] = useState(() => (runs ? clock.now() : 0));
  useEffect(() => {
    setNow((was) => was || clock.now());
    return clock.every(every, () => setNow(clock.now()));
  }, [clock, every]);
  // As it is at this drawing: a phone that slept has had no beat since.
  return now === 0 ? 0 : clock.now();
}
