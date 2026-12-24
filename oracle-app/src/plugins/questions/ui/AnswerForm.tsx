"use client";

import { type ReactNode, useEffect, useId, useRef, useState } from "react";
import { Button, Field } from "../../../sdk";
import type { Question } from "../entities/contract";
import { canSend } from "../entities/draft";
import type { AnsweringState } from "../use-cases/answering";
import { Added } from "./Added";
import styles from "./AnswerForm.module.css";
import { AskBackSheet } from "./AskBackSheet";
import { Attached } from "./Attached";
import { Choices } from "./Choices";
import { DrawSheet } from "./DrawSheet";
import { LaterSheet } from "./LaterSheet";
import { OpenAnswer } from "./OpenAnswer";
import { SpeakSheet } from "./SpeakSheet";
import type { Desk } from "./desk";
import { WORDS, wordsOfFault } from "./words";

/** The most letters of an answer, so that it stays within what a body may be. */
export const MOST_LETTERS = 3000;

interface AnswerFormProps {
  readonly question: Question;
  readonly state: AnsweringState;
  readonly desk: Desk;
  /** Opened from a notice that says: tap to hear it. */
  readonly speak: boolean;
}

type Opened = "ask" | "draw" | "speak" | "later" | null;

/** What the user can do with a question: board 14 from "Your choice" down. */
export function AnswerForm({ question, state, desk, speak }: AnswerFormProps) {
  const { answering, drawing } = desk;
  const { draft, changing } = state;
  const [opened, setOpened] = useState<Opened>(speak && !changing ? "speak" : null);
  const around = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLElement>(null);
  // Opened again to be changed: the button that did it is gone, so the keyboard goes here.
  useEffect(() => {
    if (changing) around.current?.focus();
  }, [changing]);
  const close = () => {
    setOpened(null);
    answering.forgive();
  };
  const type = () => {
    close();
    // The sheet gives the focus back to its button first.
    requestAnimationFrame(() => field.current?.focus());
  };
  const takeAway = (file: string) => {
    answering.takeAway(file);
    around.current?.focus({ preventScroll: true });
  };
  const isOpenOne = question.open !== null;
  return (
    <>
      <div ref={around} tabIndex={-1} role="group" aria-label={WORDS.yourAnswer} className={styles.form}>
        {question.open === null ? (
          <Choices question={question} picked={draft.choices} onPick={answering.pick} />
        ) : (
          <OpenAnswer
            open={question.open}
            language={question.speaking.language}
            onTake={(words) => {
              // Behind what is typed already: nothing of that is lost.
              answering.correct({ choices: [], words });
              field.current?.focus();
            }}
          />
        )}
        <Attached question={question} />
        <Field
          ref={field}
          long
          most={MOST_LETTERS}
          label={isOpenOne ? WORDS.ownOpen : WORDS.own}
          hint={isOpenOne ? WORDS.ownOpenHint : WORDS.ownHint}
          value={draft.words}
          onChange={answering.write}
        />
        <Added id={question.id} files={draft.files} onTakeAway={takeAway} />
        <Send state={state} onSend={() => void answering.send()} quiet={opened !== null}>
          <Button onClick={() => setOpened("ask")}>{WORDS.askBack}</Button>
          <Button onClick={() => setOpened("draw")}>{WORDS.photoOrDrawing}</Button>
          <Button onClick={() => setOpened("speak")}>{WORDS.speak}</Button>
          {changing ? (
            <Button onClick={answering.leaveIt}>{WORDS.leaveIt}</Button>
          ) : (
            <Button onClick={() => setOpened("later")}>{WORDS.later}</Button>
          )}
        </Send>
      </div>
      {opened === "ask" && <AskBackSheet question={question} state={state} answering={answering} onClose={close} />}
      {opened === "later" && <LaterSheet question={question} state={state} answering={answering} onClose={close} />}
      {opened === "draw" && (
        <DrawSheet question={question} drawing={drawing} picked={draft.choices} onAdd={answering.add} onClose={close} />
      )}
      {opened === "speak" && (
        <SpeakSheet question={question} state={state} answering={answering} onClose={close} onType={type} />
      )}
    </>
  );
}

interface SendProps {
  readonly state: AnsweringState;
  readonly onSend: () => void;
  /** A sheet is open that says for itself how its own sending went. */
  readonly quiet: boolean;
  readonly children: ReactNode;
}

/** The buttons, and above them how the sending goes: said where the thumb is. */
function Send({ state, onSend, quiet, children }: SendProps) {
  const about = useId();
  const { sending, unsure, fault, draft } = state;
  const ready = canSend(draft);
  const isMine = sending === "answer" && !quiet;
  return (
    <div className={styles.send}>
      <div role="status" id={about} className={styles.said}>
        {isMine && <p>{unsure ? WORDS.unsure : WORDS.sending}</p>}
        {fault?.what === "answer" && !quiet && <p className={styles.bad}>{wordsOfFault(fault)}</p>}
        {!ready && !isMine && <p className={styles.dim}>{WORDS.first}</p>}
      </div>
      <div className={styles.buttons}>
        <Button main disabled={!ready} aria-describedby={about} onClick={onSend}>
          {WORDS.send}
        </Button>
        {children}
      </div>
    </div>
  );
}
