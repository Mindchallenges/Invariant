import type { Said } from "../entities/contract";
import styles from "./Talk.module.css";
import { WORDS } from "./words";

interface LineProps {
  readonly by: "you" | "other";
  readonly name: string;
  readonly language: string | undefined;
  readonly words: string;
}

/** One thing said. Whose it is stands above it, and is not told by its side alone. */
export function Line({ by, name, language, words }: LineProps) {
  return (
    <li className={by === "you" ? styles.yours : styles.theirs}>
      <strong className={styles.name}>{name}</strong>
      <span lang={language}>{words}</span>
    </li>
  );
}

/** What the user asked back and what the agent replied, one under the other. */
export function Talk({ talk, language }: { talk: readonly Said[]; language: string }) {
  return (
    <ol className={styles.talk}>
      {talk.map(({ by, words, at }, n) => (
        <Line
          key={`${at} ${n}`}
          by={by === "you" ? "you" : "other"}
          name={by === "you" ? WORDS.you : WORDS.agent}
          language={by === "you" ? undefined : language}
          words={words}
        />
      ))}
    </ol>
  );
}
