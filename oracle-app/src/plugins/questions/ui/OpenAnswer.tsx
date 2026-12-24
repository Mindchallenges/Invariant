import { Button } from "../../../sdk";
import type { OpenAnswer as Open } from "../entities/contract";
import styles from "./OpenAnswer.module.css";
import { WORDS } from "./words";

interface OpenAnswerProps {
  readonly open: Open;
  readonly language: string;
  readonly onTake: (words: string) => void;
}

/** A question only the user can word: what helps, and what the agent would say.
 * Taking its words fills the field, and sends nothing. */
export function OpenAnswer({ open, language, onTake }: OpenAnswerProps) {
  return (
    <section className={styles.open}>
      <h3 className={styles.heading}>{WORDS.helps}</h3>
      <p lang={language}>{open.helps}</p>
      {open.example !== "" && (
        <p className={styles.dim}>
          {WORDS.example} <span lang={language}>{open.example}</span>
        </p>
      )}
      {open.answer !== "" && (
        <div className={styles.card}>
          <h4 className={styles.heading}>{WORDS.suggests}</h4>
          <p lang={language} className={styles.answer}>
            {open.answer}
          </p>
          <p className={styles.why}>
            {WORDS.recommends} <span lang={language}>{open.why}</span>
          </p>
          <Button onClick={() => onTake(open.answer)}>{WORDS.takeIt}</Button>
        </div>
      )}
    </section>
  );
}
