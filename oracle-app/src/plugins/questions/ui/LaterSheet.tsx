"use client";

import { Button, Sheet, useHost } from "../../../sdk";
import type { Question } from "../entities/contract";
import type { Answering, AnsweringState } from "../use-cases/answering";
import styles from "./sheets.module.css";
import { WORDS, wordsOfFault } from "./words";

interface LaterSheetProps {
  readonly question: Question;
  readonly state: AnsweringState;
  readonly answering: Answering;
  readonly onClose: () => void;
}

/** Putting a question off (board 18). It stays open, and nobody decides meanwhile. */
export function LaterSheet({ question, state, answering, onClose }: LaterSheetProps) {
  const { navigation } = useHost();
  const { sending, fault } = state;
  return (
    <Sheet over={question.put_off ?? WORDS.keepsWaiting} title={WORDS.remindMe} onClose={onClose}>
      <div className={styles.steps}>
        {question.later.map(({ when, words }) => (
          <Button
            key={when}
            onClick={async () => {
              if (await answering.putOff(when)) navigation.go("");
            }}
          >
            {words}
          </Button>
        ))}
        {question.put_off !== null && (
          <Button
            onClick={async () => {
              if (await answering.putOff("now")) onClose();
            }}
          >
            {WORDS.noReminder}
          </Button>
        )}
      </div>
      <div role="status" className={styles.said}>
        {sending === "later" && <p>{WORDS.puttingOff}</p>}
        {fault?.what === "later" && <p className={styles.bad}>{wordsOfFault(fault)}</p>}
      </div>
      <p className={styles.dim}>
        {WORDS.nobodyDecides} {question.asks}
      </p>
    </Sheet>
  );
}
