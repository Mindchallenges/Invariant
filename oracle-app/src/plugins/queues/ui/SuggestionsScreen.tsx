"use client";

import { useEffect, useRef, useState } from "react";
import {
  ScreenFrame, ScreenHead, TapRow, classes, tintOf, useActionState, useAfterAction, useFocusKept, useHost, usePoll, useQuery, useRunning,
} from "../../../sdk";
import type { SuggestionRow } from "../entities/contract";
import type { LookingState } from "../use-cases/lines";
import { createSuggestions } from "../use-cases/suggestions";
import { Fold } from "./Fold";
import { StopSheet } from "./StopSheet";
import styles from "./Suggestions.module.css";
import { Trouble } from "./Trouble";
import { useOpenStop } from "./looking";
import { WORDS } from "./words";

const BACK = { screen: "", words: WORDS.all };
/** No line is drawn here, so every row opens its sheet. */
const NO_LINES: LookingState<unknown>["lines"] = new Map();

/** What is suggested in one project (board 33). The address says which. */
export function SuggestionsScreen() {
  const query = useQuery();
  // The address is not told yet, and this would ask for a project without a name.
  if (query === null) return <p role="status">{WORDS.reading}</p>;
  const { project } = query;
  // An address that names none shows the way to all of them.
  if (project === undefined) return <ScreenFrame back={BACK}>{null}</ScreenFrame>;
  return <Listed key={project} project={project} query={query} />;
}

function Listed({ project, query }: { project: string; query: Readonly<Record<string, string>> }) {
  const { reader, clock } = useHost();
  const [suggestions] = useState(() => createSuggestions(reader, clock, project));
  useRunning(suggestions);
  useAfterAction(() => void suggestions.wake());
  const state = usePoll(suggestions);
  const { stop, open, close } = useOpenStop(query, NO_LINES);
  useClosedOnceDone(stop, close);
  const [isAwayOpen, setAwayOpen] = useState(false);
  const box = useRef<HTMLElement>(null);
  useFocusKept(box);
  const { data, problem } = state;
  const known = data === null ? undefined : [...data.rows, ...data.put_off].find(({ key }) => key === stop);
  const draw = (rows: readonly SuggestionRow[]) => (
    <ul className={styles.rows}>
      {rows.map(({ key, title, under }) => (
        <li key={key}>
          <TapRow title={title} under={under} onTap={() => open(key)} />
        </li>
      ))}
    </ul>
  );
  return (
    <ScreenFrame ref={box} back={BACK}>
      <ScreenHead
        over={data !== null && <strong className={classes(styles.project, tintOf(data.tint))}>{data.name}</strong>}
        title={data?.title ?? WORDS.suggestion.title}
      >
        {data !== null && <p className={styles.says}>{data.says}</p>}
        {data === null && problem === null && <p role="status">{WORDS.reading}</p>}
      </ScreenHead>
      <Trouble state={state} />
      {data !== null && (
        <div className={styles.found}>
          {data.rows.length > 0 && draw(data.rows)}
          {data.away !== null && (
            <div>
              <Fold says={data.away} open={isAwayOpen} onToggle={() => setAwayOpen(!isAwayOpen)} />
              {isAwayOpen && draw(data.put_off)}
            </div>
          )}
        </div>
      )}
      {stop !== null && (
        <StopSheet
          key={stop}
          stopKey={stop}
          known={data !== null && known !== undefined ? { name: data.name, tint: data.tint, title: known.title } : null}
          onClose={close}
          onStop={open}
        />
      )}
    </ScreenFrame>
  );
}

/** Once something was done with it, a suggestion's sheet has said all it can: the list stands there again. */
function useClosedOnceDone(stop: string | null, close: () => void): void {
  const state = useActionState();
  const isDone = state.step === "done" && state.job.ok === true;
  const last = useRef({ stop, close });
  useEffect(() => {
    last.current = { stop, close };
  });
  useEffect(() => {
    if (isDone && last.current.stop !== null) last.current.close();
  }, [isDone]);
}
