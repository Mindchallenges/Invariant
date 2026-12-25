import { useId } from "react";
import { Button, Exact } from "../../../sdk";
import type { Choice, Prompt } from "../entities/contract";
import { isGoing } from "../entities/mine";
import styles from "./Asked.module.css";
import type { FootProps } from "./Foot";
import { WORDS } from "./words";

/** What the agent asks to be allowed, and each way to answer. A tap opens its sheet and sends nothing. */
export function Permission({ asks: { says, line, choices }, now, state: { mine }, onChoice }: FootProps & { asks: Prompt; onChoice: (choice: Choice) => void }) {
  const isAnswered = mine.some((one) => one.sent.kind === "permission" && isGoing(one));
  return (
    <div role="group" aria-label={says} className={styles.asked}>
      <p className={styles.title}>{says}</p>
      {line !== null && (
        <>
          <p>{WORDS.itAsks}</p>
          <AskedLine line={line} isShort />
        </>
      )}
      {now.may.answer && choices.map((choice) => <OneChoice key={choice.number} choice={choice} disabled={isAnswered} onTap={() => onChoice(choice)} />)}
    </div>
  );
}

function OneChoice({ choice: { says, more }, disabled, onTap }: { choice: Choice; disabled: boolean; onTap: () => void }) {
  const about = useId();
  return (
    <div className={styles.choice}>
      <Button disabled={disabled} onClick={onTap} {...(more === null ? {} : { "aria-describedby": about })}>
        {says}
      </Button>
      {more !== null && (
        <p id={about} className={styles.more} dir="auto">
          <Exact>{more}</Exact>
        </p>
      )}
    </div>
  );
}

/** Exactly what is asked for. `isShort`: a long one scrolls by itself, so that its answers stay in view. */
export const AskedLine = ({ line, isShort = false }: { line: string; isShort?: boolean }) => (
  <pre className={isShort ? styles.short : styles.line} dir="ltr" {...(isShort ? { tabIndex: 0, role: "region", "aria-label": WORDS.theLine } : {})}>
    <Exact>{line}</Exact>
  </pre>
);
