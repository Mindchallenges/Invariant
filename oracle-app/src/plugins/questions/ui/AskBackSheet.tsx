"use client";

import { useEffect, useRef } from "react";
import { Button, Field, Sheet } from "../../../sdk";
import type { Question } from "../entities/contract";
import type { Answering, AnsweringState } from "../use-cases/answering";
import { Talk } from "./Talk";
import styles from "./sheets.module.css";
import { WORDS, wordsOfFault } from "./words";

const MOST_LETTERS = 2000;

interface AskBackSheetProps {
  readonly question: Question;
  readonly state: AnsweringState;
  readonly answering: Answering;
  readonly onClose: () => void;
}

/** Asking the agent something first (board 15). A reply is never an answer. */
export function AskBackSheet({ question, state, answering, onClose }: AskBackSheetProps) {
  const field = useRef<HTMLElement>(null);
  const { talk, speaking } = question;
  const { draft, sending, unsure, fault } = state;
  const isAsking = sending === "ask";
  const log = useRef<HTMLDivElement>(null);
  const mine = talk.filter((said) => said.by === "you").length;
  const before = useRef(mine);
  // What was asked stands there now, and its button has nothing to do any more.
  useEffect(() => {
    if (mine > before.current) log.current?.focus();
    before.current = mine;
  }, [mine]);
  return (
    <Sheet over={WORDS.staysOpen} title={WORDS.askBack} onClose={onClose}>
      {talk.length > 0 && (
        <div ref={log} tabIndex={-1} className={styles.talk} role="log">
          <Talk talk={talk} language={speaking.language} />
        </div>
      )}
      <div role="status" className={styles.said}>
        {isAsking && <p>{unsure ? WORDS.unsure : WORDS.asking}</p>}
        {!isAsking && talk.at(-1)?.by === "you" && <p>{WORDS.noReply}</p>}
        {fault?.what === "ask" && <p className={styles.bad}>{wordsOfFault(fault)}</p>}
      </div>
      <Field
        ref={field}
        long
        most={MOST_LETTERS}
        label={talk.length > 0 ? WORDS.somethingElse : WORDS.whatToKnow}
        value={draft.asking}
        onChange={answering.ask}
      />
      <div className={styles.steps}>
        {draft.asking === "" && talk.length === 0 && (
          <Button
            onClick={() => {
              answering.ask(`${WORDS.cannotDecide}. `);
              field.current?.focus();
            }}
          >
            {WORDS.cannotDecide}
          </Button>
        )}
        <Button main disabled={draft.asking.trim() === ""} onClick={() => void answering.askBack()}>
          {WORDS.ask}
        </Button>
        <Button onClick={onClose}>{WORDS.backToChoice}</Button>
      </div>
    </Sheet>
  );
}
