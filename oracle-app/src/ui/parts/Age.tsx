"use client";

import { type PollState, freshnessOf } from "../../entities/poll";
import type { Clock } from "../../use-cases/ports";
import { classes } from "../css";
import { useNow } from "../host";
import { wordsOfAge } from "../words";
import styles from "./Age.module.css";

/**
 * How old what is shown is, on every screen, in `bad` once it is stale
 * (ADR-008 D6). It counts each second, so it is no live region: a screen
 * reader would never fall silent.
 */
export function Age({ state, clock }: { state: PollState<unknown>; clock: Clock }) {
  const freshness = freshnessOf(state, useNow(clock));
  const stale = freshness.kind !== "live" || state.problem !== null;
  return <p className={classes(styles.age, stale && styles.stale)}>{wordsOfAge(freshness)}</p>;
}
