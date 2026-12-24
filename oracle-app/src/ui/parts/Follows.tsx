import type { Follows as Following } from "../../entities/contract/shared";
import { leadOf } from "../../entities/follows";
import styles from "./Follows.module.css";

/**
 * What comes of a choice. What is permanent has a frame in the attention colour,
 * and its own word for it, so it is told by more than a colour. It has no way to
 * be folded: nobody is to find out afterwards.
 */
export function Follows({ follows: { permanent, says, adds } }: { follows: Following }) {
  const { lead, rest } = leadOf(says);
  return (
    <div className={permanent ? styles.permanent : styles.passing}>
      <p>
        <strong className={styles.lead}>{lead}</strong>
        {rest}
      </p>
      {adds !== null && <p>{adds}</p>}
    </div>
  );
}
