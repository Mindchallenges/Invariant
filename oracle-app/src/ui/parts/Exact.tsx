import { piecesOf } from "../../entities/exact";
import styles from "./Exact.module.css";

/**
 * A text that is run or allowed as it stands. A browser would break it after a hyphen,
 * and "--month" would be read as two; here it breaks at its spaces, and a word only
 * where it is longer than the line. What is copied of it is the text itself.
 */
export const Exact = ({ children }: { children: string }) =>
  piecesOf(children).map(({ text, isWord }, at) =>
    isWord ? (
      <span key={at} className={styles.word}>
        {text}
      </span>
    ) : (
      text
    ),
  );
