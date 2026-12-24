"use client";

import { Button, Sheet, useHost } from "../../../sdk";
import type { Question } from "../entities/contract";
import { Answer } from "./Answer";
import type { Desk } from "./desk";
import styles from "./sheets.module.css";
import { WORDS } from "./words";

/** After sending: what was kept, whether the agent has it, and the minute to change it. */
export function Sent({ question, desk }: { question: Question; desk: Desk }) {
  const { navigation } = useHost();
  const { answer, following } = question;
  if (answer === null) return null;
  return (
    <Sheet over={WORDS.sentTo} title={WORDS.written} onClose={desk.answering.seen}>
      <div className={styles.large}>
        <Answer question={question} answer={answer} />
      </div>
      <p role="status" className={styles.dim}>
        {answer.got}
      </p>
      <div className={styles.steps}>
        {following !== null && (
          <Button main onClick={() => navigation.go("question", { id: following })}>
            {WORDS.nextQuestion}
          </Button>
        )}
        <Button main={following === null} onClick={() => navigation.go("")}>
          {WORDS.done}
        </Button>
        {answer.until !== null && <Button onClick={desk.answering.change}>{WORDS.change}</Button>}
      </div>
    </Sheet>
  );
}
