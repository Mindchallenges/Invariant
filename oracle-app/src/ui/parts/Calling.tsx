"use client";

import { useSyncExternalStore } from "react";
import type { Calls } from "../../use-cases/calls";
import { WORDS } from "../words";
import { Button } from "./Button";
import styles from "./Calling.module.css";

const SAID = WORDS.calling;

/** A notice was tapped while something is half done: it is said, and the app stays (ADR-045 I14). */
export function Calling({ calls }: { calls: Pick<Calls, "state" | "watch" | "open" | "forget"> }) {
  const call = useSyncExternalStore(calls.watch, calls.state, () => null);
  // The region is there before its words are, or they are not read out.
  return (
    <div role="status" className={styles.place}>
      {call !== null && (
        <div className={styles.calling}>
          <p className={styles.says}>{SAID.says}</p>
          <Button onClick={calls.open}>{SAID.open}</Button>
          <Button onClick={calls.forget}>{SAID.notNow}</Button>
        </div>
      )}
    </div>
  );
}
