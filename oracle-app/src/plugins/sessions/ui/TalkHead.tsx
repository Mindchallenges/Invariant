import { Back, ScreenHead, classes, tintOf, wordsOfProblem } from "../../../sdk";
import type { Conversation } from "../entities/contract";
import type { TalkingState } from "../use-cases/talking";
import { Do } from "./Doing";
import styles from "./TalkHead.module.css";
import { Answer } from "./Suggested";
import { WORDS } from "./words";

/** The way back to what this conversation belongs to: its task, by its title, or else the lines. */
const BackFrom = ({ now: { task, title } }: { now: Conversation }) =>
  task === null ? (
    <Back screen="">{WORDS.allLines}</Back>
  ) : (
    <Back screen="task" query={{ key: task }}>
      {title}
    </Back>
  );

interface TalkHeadProps {
  readonly now: Conversation;
  readonly state: TalkingState;
  /** Why the conversation is not there any more, or null. */
  readonly gone: string | null;
}

/** Whose it is, what it is, and who waits for whom. The way to what waits outside of it stands right below. */
export function TalkHead({ now, state: { problem, failures }, gone }: TalkHeadProps) {
  const { name, tint, title, says, tone, answer } = now;
  return (
    <>
      <BackFrom now={now} />
      <ScreenHead
        title={title}
        over={
          <>
            <strong className={tintOf(tint)}>{name}</strong>
            {WORDS.itsTalk}
          </>
        }
      >
        <p className={styles[gone === null ? tone : "plain"]}>{gone ?? says}</p>
        {answer !== null && gone === null && <Answer step={answer} isMain />}
        {problem !== null && gone === null && <p className={styles.dim}>{wordsOfProblem(problem, failures)}</p>}
      </ScreenHead>
    </>
  );
}

/** The same in one row, while somebody reads. */
export const HeadRow = ({ now: { title, short, tone }, state: { problem } }: Omit<TalkHeadProps, "gone">) => (
  <>
    <strong className={styles.title}>{title}</strong>{" "}
    <span className={classes(styles.short, problem === null ? styles[tone] : styles.dim)}>{problem === null ? short : WORDS.notCurrent}</span>
  </>
);

/** What does not fold away with the head: the way to what waits outside of the conversation. */
export const HeadWay = ({ now: { answer } }: Pick<TalkHeadProps, "now">) =>
  answer === null ? null : (
    <div className={styles.way}>
      <Do main action={answer.action} />
    </div>
  );
