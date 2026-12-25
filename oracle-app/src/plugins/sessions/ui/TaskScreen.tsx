"use client";

import { useEffect, useRef } from "react";
import { Button, Column, Columns, ScreenFrame, Technical, useFocusKept, useHost, useQuery, wordsOfProblem } from "../../../sdk";
import { wayIn } from "../entities/task";
import { Far } from "./Far";
import { Head } from "./Head";
import { LeftOver } from "./LeftOver";
import { More, Recent } from "./More";
import { Stops } from "./Stops";
import { Going, Last, Next } from "./Stands";
import styles from "./TaskScreen.module.css";
import { ToldBefore, type ToldProps } from "./Told";
import { useGoingAlong, useShared, useTelling } from "./desk";
import { WORDS } from "./words";

/** One task, whole (boards 21 and 22). The address says which. */
export function TaskScreen() {
  const query = useQuery();
  if (query === null) return <p role="status">{WORDS.reading}</p>;
  const { key } = query;
  // Another task is another conversation: nothing of one is ever told the other.
  return key === undefined ? <NoTask /> : <OneTask key={key} name={key} />;
}

/** The address names none. Every task stands on a line, so it leads there. */
function NoTask() {
  const { navigation } = useHost();
  useEffect(() => navigation.instead(""), [navigation]);
  return <p role="status">{WORDS.toLines}</p>;
}

function OneTask({ name }: { name: string }) {
  const { telling, state } = useTelling(name, useShared(), useGoingAlong());
  const { navigation } = useHost();
  const box = useRef<HTMLElement>(null);
  useFocusKept(box);
  const { data, problem, failures } = state.task;
  // No line has it any more. What was read of it last is no news then, and nothing can be done.
  const isGone = problem?.kind === "refused" && problem.status === 404;
  const task = isGone ? null : data;
  return (
    <ScreenFrame ref={box} back={{ screen: "", words: WORDS.allLines }}>
      {(data === null || problem !== null) && (
        <p role="status">{problem === null ? (state.wasRead ? WORDS.readingAgain : WORDS.reading) : wordsOfProblem(problem, failures)}</p>
      )}
      {isGone && <Button onClick={() => navigation.go("")}>{WORDS.lines}</Button>}
      {task === null ? data !== null && <LeftOver task={null} telling={telling} state={state} /> : <Whole task={task} telling={telling} state={state} />}
    </ScreenFrame>
  );
}

function Whole({ task, telling, state }: ToldProps) {
  const { told, isFromBefore } = state;
  /** No way on the screen says what became of it. */
  const isApart = told !== null && (isFromBefore || wayIn(task, told) === null);
  const technical = [...task.stopped.flatMap((one) => one.technical), ...task.technical];
  return (
    <div className={styles.whole}>
      <Head task={task} />
      {isApart && <ToldBefore state={state} telling={telling} />}
      <LeftOver task={task} telling={telling} state={state} />
      <Stops task={task} telling={telling} state={state} />
      <Columns>
        <Column>
          <Going going={task.going} />
          <Next step={task.step} isMain={task.signoff === null && task.answer === null} />
          <Last task={task} />
        </Column>
        <Column>
          <Far far={task.far} tint={task.tint} />
          <More more={task.more} />
          <Recent recent={task.recent} />
          {task.facts.length > 0 && (
            <ul className={styles.facts}>
              {task.facts.map(({ name, value }) => (
                <li key={name}>
                  {name} {value}
                </li>
              ))}
            </ul>
          )}
          <Technical details={technical} />
        </Column>
      </Columns>
    </div>
  );
}
