import { ScreenHead, tintOf } from "../../../sdk";
import type { Task } from "../entities/contract";
import { Do } from "./Doing";
import styles from "./Head.module.css";
import { Answer } from "./Suggested";
import { WORDS } from "./words";

/** Whose it is, what it is, and whether anything is asked. The way to do that stands right below, before all else. */
export function Head({ task: { name, tint, route, title, says, tone, signoff, answer } }: { task: Task }) {
  return (
    <ScreenHead
      title={title}
      over={
        <>
          <strong className={tintOf(tint)}>{name}</strong>
          {route !== null && `, ${route}`}
        </>
      }
    >
      <p className={styles[tone]}>{says}</p>
      {signoff !== null && (
        <div>
          <Do main action={{ id: "signoff", words: WORDS.look, confirm: null, opens: signoff, note: null }} />
        </div>
      )}
      {answer !== null && <Answer step={answer} isMain={signoff === null} />}
    </ScreenHead>
  );
}
