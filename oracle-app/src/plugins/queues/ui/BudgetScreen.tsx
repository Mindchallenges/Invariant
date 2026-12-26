"use client";

import { type ReactNode, useRef, useState } from "react";
import {
  Act, Ago, Column, Line, ScreenFrame, ScreenHead, ScreenLink, useAfterAction, useFocusKept, useHasScreen, useHost, usePoll, useRunning,
} from "../../../sdk";
import type { Budget } from "../entities/contract";
import { createBudget } from "../use-cases/budget";
import styles from "./BudgetScreen.module.css";
import { Lock } from "./Lock";
import { Meter } from "./Meter";
import { Trouble } from "./Trouble";
import { WORDS, unbroken } from "./words";

const SAID = WORDS.budget;

/** The week's budget (board 27): how much is used, where the lines stop, and what follows from it. */
export function BudgetScreen() {
  const { reader, clock } = useHost();
  const [budget] = useState(() => createBudget(reader, clock));
  useRunning(budget);
  // Once the user let the lines go ahead, it is not asked a second time.
  useAfterAction(() => void budget.wake());
  const state = usePoll(budget);
  const box = useRef<HTMLElement>(null);
  useFocusKept(box);
  const { data, problem } = state;
  return (
    <ScreenFrame ref={box} back={{ screen: "", words: WORDS.all }}>
      <ScreenHead title={SAID.title}>
        {data !== null && <p>{unbroken(data.says)}</p>}
        {data === null && problem === null && <p role="status">{SAID.reading}</p>}
      </ScreenHead>
      <Trouble state={state} />
      {data !== null && (
        <Column>
          <Stands budget={data} />
          <GoAhead budget={data} />
          <ul className={styles.rows}>
            <Limit budget={data} />
            {data.hours !== null && (
              <li className={styles.row}>
                <Says name={SAID.hours} under={data.hours.says} value={data.hours.share} />
              </li>
            )}
          </ul>
          <div className={styles.about}>
            <p>{data.counts}</p>
            {data.read !== null && (
              <p>
                {SAID.read} <Ago since={data.read} />. {data.reads}
              </p>
            )}
          </div>
        </Column>
      )}
    </ScreenFrame>
  );
}

/** What is used and until when, or what was known last; below it what goes on although the limit is reached. */
function Stands({ budget: { used, share, limit, stops, begins, goes, last, line } }: { budget: Budget }) {
  return (
    <>
      <div className={styles.panel}>
        {used !== null && share !== null && (
          <>
            <p>
              <strong className={styles.share}>{share}</strong> {SAID.used}
            </p>
            <Meter used={used} share={share} limit={limit} stops={stops} />
          </>
        )}
        {last !== null && <p>{unbroken(last)}</p>}
        {line !== null && <Line line={line} />}
        {begins !== null && <p>{begins}</p>}
      </div>
      {goes !== null && (
        <p className={styles.panel}>
          <span>
            <strong>{goes.first}</strong> {goes.rest}
          </span>
        </p>
      )}
    </>
  );
}

/** It asks first, so nothing here opens a stop. */
const NO_STOP = () => undefined;

function GoAhead({ budget: { action, then } }: { budget: Budget }) {
  if (then === null) return null;
  return (
    <div className={styles.ahead}>
      {action !== null && <Act main action={action} onStop={NO_STOP} />}
      <p className={styles.then}>{then}</p>
    </div>
  );
}

/** The limit. It opens its setting where this app has one to open. */
function Limit({ budget: { setting, stops } }: { budget: Budget }) {
  const hasScreen = useHasScreen(setting?.to ?? "");
  if (setting === null || !hasScreen) {
    return (
      <li className={styles.row}>
        <Says name={SAID.limit} under={`${SAID.everyProject} ${SAID.atTheMac}`} value={stops} />
      </li>
    );
  }
  return (
    <li>
      <ScreenLink screen={setting.to} query={setting.query} className={styles.row}>
        <Says name={SAID.limit} under={SAID.everyProject} value={stops}>
          <Lock says={SAID.lock} />
          <svg className={styles.leads} viewBox="0 0 16 16" aria-hidden="true">
            <path d="m6 3 5 5-5 5" />
          </svg>
        </Says>
      </ScreenLink>
    </li>
  );
}

interface SaysProps {
  readonly name: string;
  readonly under: string;
  readonly value: string;
  readonly children?: ReactNode;
}

/** A row's name with its sentence, and its figure at the right. */
const Says = ({ name, under, value, children }: SaysProps) => (
  <>
    <span className={styles.name}>
      <strong>{name}</strong> <span className={styles.under}>{under}</span>
    </span>{" "}
    <span className={styles.value}>
      <strong>{value}</strong>
      {children}
    </span>
  </>
);
