"use client";

import { useCallback, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { type Reader, useAfterAction, useHere, useHost, useRunning } from "../../../sdk";
import type { Lines, Project, Stop } from "../entities/contract";
import { type Looking, type LookingState, createFront, createOne } from "../use-cases/lines";
import type { Known } from "./StopSheet";
import { useOpenTask } from "./task";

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

type Query = Readonly<Record<string, string>>;

type Drawn = LookingState<unknown>["lines"];

/** A stop that is drawn, with its line; null where no line has it. */
function drawnIn(lines: Drawn, key: string | null): { readonly stop: Stop; readonly known: Known } | null {
  for (const { line, shown } of lines.values()) {
    const stop = [...shown.now, ...shown.next, ...shown.past].find((one) => one.key === key);
    if (stop !== undefined) return { stop, known: { name: line.name, tint: line.tint, title: stop.title } };
  }
  return null;
}

/**
 * What lies over the screen stands in its address, so that Back closes it.
 *
 * @param below what the address says without it
 */
function useOver(below: Query) {
  const here = useHere();
  const base = useRef(below);
  base.current = below;
  /** Whether it was opened from here, so that closing it is going back. */
  const pushed = useRef(false);
  const open = useCallback(
    (more: Query) => {
      here.push({ ...base.current, ...more });
      pushed.current = true;
    },
    [here],
  );
  const close = useCallback(() => {
    if (pushed.current) here.back();
    else here.replace(base.current);
    pushed.current = false;
  }, [here]);
  return { open, close };
}

/** The sheet that adds a task. */
export function useOpenAdding({ add, ...below }: Query) {
  const { open, close } = useOver(below);
  return { isAdding: add !== undefined, openAdding: () => open({ add: "1" }), closeAdding: close };
}

/** A sheet another feature has on a project's screen, by its id. */
export function useOpenSheet(query: Query) {
  const { sheet = null, ...below } = query;
  const { open, close } = useOver(below);
  return { sheet, openSheet: (id: string) => open({ sheet: id }), closeSheet: close };
}

/**
 * Opens a stop: its task's own screen where it has one, else its sheet, which
 * stands in the address.
 */
export function useOpenStop(query: Query, lines: Drawn) {
  const openTask = useOpenTask();
  const drawn = useRef(lines);
  drawn.current = lines;
  const { stop = null, ...rest } = query;
  const { open: over, close } = useOver(rest);
  const open = useCallback(
    (key: string) => {
      if (openTask !== null && drawnIn(drawn.current, key)?.stop.opens === "task") return openTask(key);
      over({ stop: key });
    },
    [over, openTask],
  );
  return { stop, open, close };
}

/** What the lines say of a stop. */
export const useKnown = (lines: Drawn, key: string | null): Known | null =>
  useMemo(() => drawnIn(lines, key)?.known ?? null, [lines, key]);
