import { Mark, type MarkName, Part, type Rail, classes, tintOf } from "../../../sdk";
import type { Task } from "../entities/contract";
import { type Stands, placed } from "../entities/task";
import styles from "./Far.module.css";
import { WORDS } from "./words";

/** The marks of a line's stops: behind, where it is, and to come. */
const MARKS: Readonly<Record<Stands, MarkName>> = { behind: "disc", here: "hub", ahead: "ring" };

/** How far it is: its plan counted, then its route down a rail in the project's colour. */
export function Far({ far, tint }: Pick<Task, "far" | "tint">) {
  if (far === null) return null;
  const parts = placed(far.parts);
  const railAt = (at: number): Rail => {
    if (parts[at] === undefined) return "none";
    return parts[at].stands === "ahead" ? "thin" : "thick";
  };
  return (
    <Part title={WORDS.far}>
      <p>{far.says}</p>
      {parts.length > 0 && (
        <ol className={classes(styles.route, tintOf(tint))} aria-label={WORDS.far}>
          {parts.map(({ part: { title, says }, stands }, at) => (
            <li key={title} className={styles.part} aria-current={stands === "here" ? "step" : undefined}>
              <Mark down mark={MARKS[stands]} rails={[at === 0 ? "none" : railAt(at), railAt(at + 1)]} />
              <span className={classes(styles.words, stands === "here" && styles.here)}>
                <span>{title}</span> {says !== null && <span className={styles.says}>{says}</span>}
              </span>
            </li>
          ))}
        </ol>
      )}
    </Part>
  );
}
