import type { Answered, Question } from "../entities/contract";
import { addressOfFile, titlesOf } from "../entities/question";
import styles from "./Answer.module.css";
import { WORDS } from "./words";

/** An answer in full, as it was kept: the choices, the words, the pictures. */
export function Answer({ question, answer }: { question: Question; answer: Answered }) {
  return (
    <div className={styles.answer}>
      {titlesOf(question, answer).map((title) => (
        <p key={title} className={styles.choice} lang={question.speaking.language}>
          {title}
        </p>
      ))}
      {answer.words !== "" && <p className={styles.words}>{answer.words}</p>}
      {answer.files.map((file) => (
        <img key={file} src={addressOfFile(question.id, file)} alt={WORDS.added} className={styles.picture} />
      ))}
    </div>
  );
}
