"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  Button, Sheet, Technical, classes, tintOf, useActionState, useAfterAction, useHost, usePoll, useRunning, wordsOfProblem,
} from "../../../sdk";
import { createStop, isGone } from "../use-cases/stop";
import { Acts } from "./Acts";
import styles from "./StopSheet.module.css";
import { SuggestionFoot, SuggestionText } from "./Suggestion";
import { cellIn } from "./cells";
import { useOpenTask } from "./task";
import { WORDS } from "./words";

/** What the line already says of the stop, for the moment before its sheet is read. */
export interface Known {
  readonly name: string;
  readonly tint: number;
  readonly title: string;
}

interface StopSheetProps {
  readonly stopKey: string;
  readonly known: Known | null;
  readonly onClose: () => void;
  readonly onStop: (key: string) => void;
}

/** One stop, tapped (board 3): how it stands, what that means, and what may be done. Of a suggestion that is its whole text. */
export function StopSheet({ stopKey, known, onClose, onStop }: StopSheetProps) {
  const { reader, clock } = useHost();
  const [stop] = useState(() => createStop(reader, clock, stopKey));
  useRunning(stop);
  const state = usePoll(stop);
  useAfterAction(() => void stop.wake());
  const inside = useRef<HTMLDivElement>(null);
  useFocusInside(inside);
  useFocusBack(stopKey);

  const openTask = useOpenTask();
  const { data, problem } = state;
  /** It got its conversation while its sheet is open. */
  const hasTask = data?.opens === "task" && openTask !== null;
  const gone = isGone(state);
  const head = data ?? known;
  const over = head !== null && <strong className={classes(styles.project, tintOf(head.tint))}>{head.name}</strong>;
  const suggestion = gone ? null : (data?.suggestion ?? null);
  return (
    <Sheet
      over={over}
      title={head?.title ?? WORDS.stop}
      onClose={onClose}
      foot={
        data !== null && suggestion !== null ? (
          <SuggestionFoot actions={data.actions} suggestion={suggestion} over={over} onStop={onStop} />
        ) : undefined
      }
    >
      <div ref={inside} tabIndex={-1} className={styles.inside}>
        {data !== null && !gone && (
          <>
            <p className={styles.stands}>{data.stands}</p>
            {suggestion === null && <p className={styles.means}>{data.means.join(" ")}</p>}
            {suggestion !== null && <SuggestionText sheet={data} suggestion={suggestion} onStop={onStop} />}
          </>
        )}
        {(data === null || problem !== null) && (
          <p role="status" className={styles.means}>
            {problem === null ? WORDS.readingStop : wordsOfProblem(problem, state.failures)}
          </p>
        )}
        {data !== null && !gone && (
          <>
            {suggestion === null && (hasTask || data.actions.length > 0) && (
              <div className={styles.acts}>
                {hasTask && (
                  <Button main onClick={() => openTask(data.key)}>
                    {WORDS.openTask}
                  </Button>
                )}
                <Acts actions={data.actions} hasMain={!hasTask} onStop={onStop} />
              </div>
            )}
            {data.facts.length > 0 && (
              <ul className={styles.facts}>
                {data.facts.map(({ name, value }) => (
                  <li key={name}>
                    {name} {value}
                  </li>
                ))}
              </ul>
            )}
            <Technical details={data.technical} />
          </>
        )}
      </div>
    </Sheet>
  );
}

/** A button that had the keyboard and is gone, since it was done, leaves it to the sheet. */
function useFocusInside(inside: { readonly current: HTMLElement | null }): void {
  const { step } = useActionState();
  useLayoutEffect(() => {
    if (step === "none" && document.activeElement === document.body) inside.current?.focus({ preventScroll: true });
  });
}

/**
 * The browser gives the keyboard back to the button that opened the sheet. Where
 * the line drew that stop anew meanwhile, there is no such button any more.
 */
function useFocusBack(key: string): void {
  useEffect(
    () => () => {
      if (document.activeElement === document.body) cellIn(document.body, key)?.focus({ preventScroll: true });
    },
    [key],
  );
}
