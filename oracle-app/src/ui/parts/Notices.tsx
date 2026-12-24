import styles from "./Notices.module.css";

/** What is wrong with the page itself, a sentence each, read out as it comes. */
export function Notices({ say }: { say: readonly (string | null)[] }) {
  // The region is there before its text is: one that arrives together with
  // its text is not announced.
  return (
    <div role="status">
      {say.filter((sentence) => sentence !== null).map((sentence) => (
        <p key={sentence} className={styles.notice}>
          {sentence}
        </p>
      ))}
    </div>
  );
}
