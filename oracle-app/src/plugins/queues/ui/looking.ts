"use client";

import { type RefObject, useCallback, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { type Reader, useActionState, useHere, useHost, useRunning } from "../../../sdk";
import type { Lines, Project } from "../entities/contract";
import { type Looking, type LookingState, createFront, createOne } from "../use-cases/lines";
import { type Known, useAfterAction } from "./StopSheet";

interface Lasting {
  front: Looking<Lines> | null;
  readonly projects: Map<string, Looking<Project>>;
}

/**
 * What was read and loaded outlives its screen, for as long as the page is open:
 * whoever comes back finds each line where they left it, and at once.
 */
const LASTING = new WeakMap<Reader, Lasting>();

function lastingOf(reader: Reader): Lasting {
  const lasting = LASTING.get(reader) ?? { front: null, projects: new Map() };
  LASTING.set(reader, lasting);
  return lasting;
}

function useLooking<T>(looking: Looking<T>): [LookingState<T>, Looking<T>] {
  useRunning(looking);
  // The line is read at once, not five seconds after something was done to it.
  useAfterAction(() => void looking.wake());
  return [useSyncExternalStore(looking.watch, looking.state, looking.state), looking];
}

export function useFront(): [LookingState<Lines>, Looking<Lines>] {
  const { reader, clock } = useHost();
  const [front] = useState(() => (lastingOf(reader).front ??= createFront(reader, clock)));
  return useLooking(front);
}

export function useOne(project: string): [LookingState<Project>, Looking<Project>] {
  const { reader, clock } = useHost();
  const [one] = useState(() => {
    const { projects } = lastingOf(reader);
    const found = projects.get(project) ?? createOne(reader, clock, project);
    projects.set(project, found);
    return found;
  });
  return useLooking(one);
}

/** After an action whose button has gone with what it did, the screen has the keyboard, and not nothing. */
export function useFocusKept(box: RefObject<HTMLElement | null>): void {
  const { step } = useActionState();
  const last = useRef(step);
  useLayoutEffect(() => {
    const isPutAway = step === "none" && last.current !== "none";
    last.current = step;
    if (isPutAway && document.activeElement === document.body) box.current?.focus({ preventScroll: true });
  }, [step, box]);
}

type Query = Readonly<Record<string, string>>;

/** The sheet that is open stands in the address, so that Back closes it. */
export function useOpenStop(query: Query) {
  const here = useHere();
  const { stop = null, ...rest } = query;
  const base = useRef<Query>(rest);
  base.current = rest;
  /** Whether it was opened from here, so that closing it is going back. */
  const pushed = useRef(false);
  const open = useCallback(
    (key: string) => {
      here.push({ ...base.current, stop: key });
      pushed.current = true;
    },
    [here],
  );
  const close = useCallback(() => {
    if (pushed.current) here.back();
    else here.replace(base.current);
    pushed.current = false;
  }, [here]);
  return { stop, open, close };
}

/** What the lines say of a stop. */
export function useKnown(lines: LookingState<unknown>["lines"], key: string | null): Known | null {
  return useMemo(() => {
    for (const { line, shown } of lines.values()) {
      const stop = [...shown.now, ...shown.next, ...shown.past].find((one) => one.key === key);
      if (stop !== undefined) return { name: line.name, tint: line.tint, title: stop.title };
    }
    return null;
  }, [lines, key]);
}
