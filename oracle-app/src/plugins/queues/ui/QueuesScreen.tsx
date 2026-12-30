"use client";

import { useRef } from "react";
import { useFocusKept, useQuery } from "../../../sdk";
import type { Lines } from "../entities/contract";
import type { Looking, LookingState } from "../use-cases/lines";
import { Leads } from "./Acts";
import { Fold } from "./Fold";
import { Line } from "./Line";
import styles from "./Screens.module.css";
import { StopSheet } from "./StopSheet";
import { Suggested } from "./Suggested";
import { Trouble } from "./Trouble";
import { Waits } from "./Waits";
import { callsIn, useCountedTab } from "./counted";
import { useFront, useKnown, useOpenStop } from "./looking";
import { block, useHeldPage } from "./scrolling";
import { WORDS } from "./words";

/** The projects with nothing to do, among the folds that are open. */
const RESTING = "resting";

/** The first screen (boards 1, 2 and 28 B): the user's calls, what is suggested, a line for each project, the counts. */
export function QueuesScreen() {
  const [state, looking] = useFront();
  const { stop, open, close } = useOpenStop(useQuery() ?? {}, state.lines);
  const known = useKnown(state.lines, stop);
  const { data } = state;
  useCountedTab(callsIn(data?.waits ?? []));
  return (
    <>
      {data === null && state.problem === null && <p role="status">{WORDS.reading}</p>}
      <Trouble state={state} />
      {data !== null && <Front data={data} state={state} looking={looking} onOpen={open} />}
      {stop !== null && <StopSheet key={stop} stopKey={stop} known={known} onClose={close} onStop={open} />}
    </>
  );
}

interface FrontProps {
  readonly data: Lines;
  readonly state: LookingState<Lines>;
  readonly looking: Looking<Lines>;
  readonly onOpen: (stop: string) => void;
}

function Front({ data, state, looking, onOpen }: FrontProps) {
  const box = useRef<HTMLDivElement>(null);
  useHeldPage(box, null);
  useFocusKept(box);
  const isOpen = state.open.has(RESTING);
  const folds = data.resting !== null;
  const draw = (rests: boolean) =>
    data.lines.map(({ project, rests: isResting }) => {
      const line = state.lines.get(project);
      if (line === undefined || (folds && isResting) !== rests) return null;
      return <Line key={project} state={line} held={looking.held} onMore={looking.more} onOpen={onOpen} />;
    });
  return (
    <div ref={box} tabIndex={-1} className={styles.front}>
      {data.nothing !== null && <p className={styles.asked}>{data.nothing}</p>}
      <Waits cards={data.waits} open={state.open} onToggle={looking.toggle} onStop={onOpen} />
      <Suggested rows={data.suggested} />
      {data.lines.length === 0 && <p className={styles.asked}>{WORDS.none}</p>}
      {draw(false)}
      {data.resting !== null && (
        <div {...block}>
          <Fold says={data.resting} open={isOpen} onToggle={() => looking.toggle(RESTING)} />
        </div>
      )}
      {isOpen && draw(true)}
      {data.counts.length > 0 && (
        <ul className={styles.counts}>
          {data.counts.map(({ id, says, opens }) => (
            <li key={id} className={styles.count}>
              <Leads opens={opens} onStop={onOpen}>
                {says}
              </Leads>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
