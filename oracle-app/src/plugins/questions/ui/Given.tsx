"use client";

import { Button, Field, useHost } from "../../../sdk";
import type { Question } from "../entities/contract";
import { EMPTY, canSend } from "../entities/draft";
import { titlesOf } from "../entities/question";
import type { AnsweringState } from "../use-cases/answering";
import { Added } from "./Added";
import { Answer } from "./Answer";
import styles from "./Given.module.css";
import { type Desk, useFocus } from "./desk";
import { WORDS } from "./words";

interface GivenProps {
  readonly question: Question;
  readonly state: AnsweringState;
  readonly desk: Desk;
  /** It was open a moment ago, and the form that was there is gone. */
  readonly fresh: boolean;
}

/** What became of a question that takes no answer any more: where it was
 * answered and how, or why it was taken back. */
export function Given({ question, state, desk, fresh }: GivenProps) {
  const { navigation } = useHost();
  const heading = useFocus<HTMLHeadingElement>(fresh);
  const { answer, following } = question;
  const { draft } = state;
  return (
    <>
      <section className={styles.given} role="status">
        <h3 ref={heading} tabIndex={-1} className={styles.heading}>
          {question.taken_back === null ? answer?.where : WORDS.takenBack}
        </h3>
        {question.taken_back !== null && <p lang={question.speaking.language}>{question.taken_back}</p>}
        {answer !== null && question.taken_back === null && (
          <>
            <Answer question={question} answer={answer} />
            <p className={styles.dim}>{answer.got}</p>
          </>
        )}
      </section>
      {canSend(draft) && !state.sent && (
        <section className={styles.unsent}>
          <p>{draft.words === "" ? WORDS.notSentOther : WORDS.notSent}</p>
          {titlesOf(question, draft).map((title) => (
            <p key={title} lang={question.speaking.language}>
              <strong>{title}</strong>
            </p>
          ))}
          {draft.words !== "" && (
            <Field long label={WORDS.own} hint={WORDS.notSentHint} value={draft.words} onChange={desk.answering.write} />
          )}
          <Added id={question.id} files={draft.files} onTakeAway={desk.answering.takeAway} />
          <Button
            onClick={() => {
              desk.answering.pick(EMPTY.choices);
              desk.answering.write(EMPTY.words);
              for (const { file } of draft.files) desk.answering.takeAway(file);
              heading.current?.focus();
            }}
          >
            {WORDS.clear}
          </Button>
        </section>
      )}
      <div className={styles.buttons}>
        {following !== null && (
          <Button main onClick={() => navigation.go("question", { id: following })}>
            {WORDS.nextQuestion}
          </Button>
        )}
        <Button main={following === null} onClick={() => navigation.go("")}>
          {WORDS.lines}
        </Button>
        {(answer?.until ?? null) !== null && <Button onClick={desk.answering.change}>{WORDS.change}</Button>}
      </div>
    </>
  );
}
