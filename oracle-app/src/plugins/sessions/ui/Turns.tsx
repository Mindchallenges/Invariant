import { Fragment } from "react";
import { Button, Heard, Row, useFocusHeld } from "../../../sdk";
import type { Turn } from "../entities/contract";
import { type Mine, laidOut } from "../entities/mine";
import type { Talking, TalkingState } from "../use-cases/talking";
import { Became } from "./Became";
import { AsTyped, Bubble } from "./Bubble";
import { Said } from "./Said";
import styles from "./Turns.module.css";
import { turnPlace } from "./reading";
import { WORDS, wordsOfFurther } from "./words";

interface TurnsProps {
  readonly state: TalkingState;
  readonly talking: Pick<Talking, "undo" | "again" | "furtherAgain">;
}

/** What was said, the oldest first, with what was sent from here where it belongs. */
export function Turns({ state, talking }: TurnsProps) {
  const held = useFocusHeld();
  const { talk, now } = state;
  const all = laidOut(talk?.turns ?? [], state.mine);
  return (
    <section {...held} className={styles.turns} aria-label={WORDS.talk}>
      {talk === null && <p>{WORDS.readingAgain}</p>}
      {talk !== null && <Before state={state} talking={talking} />}
      {talk !== null && all.length === 0 && now?.may.write === true && <p>{WORDS.nothingSaid}</p>}
      {all.map((one, at) =>
        one.kind === "sent" ? (
          <MyOwn key={one.mine.sent.id} mine={one.mine} state={state} talking={talking} />
        ) : (
          <Fragment key={one.turn.key}>
            <OneTurn turn={one.turn} isFirst={!isAgents(all[at - 1])} />
            {one.mine !== null && <Line mine={one.mine} state={state} talking={talking} />}
          </Fragment>
        ),
      )}
    </section>
  );
}

const isAgents = (one: ReturnType<typeof laidOut>[number] | undefined) => one?.kind === "turn" && one.turn.by !== "you";

/** What stands above the first turn: that more is read, or why it is not. */
function Before({ state: { talk, further }, talking }: TurnsProps) {
  const { isReading, problem } = further;
  if (problem !== null) {
    return (
      <div className={styles.before} role="status">
        <p>{wordsOfFurther(problem)}</p>
        <Button onClick={() => void talking.furtherAgain()}>{WORDS.tryAgain}</Button>
      </div>
    );
  }
  if (isReading) return <p className={styles.dim}>{WORDS.readingFurther}</p>;
  return talk?.unread === null || talk === null ? null : <p className={styles.dim}>{talk.unread}</p>;
}

/** @param isFirst the first of the agent's in a row, which says whose they are */
function OneTurn({ turn: { key, by, text, cut, steps }, isFirst }: { turn: Turn; isFirst: boolean }) {
  if (by === "steps") {
    return (
      <div {...turnPlace(key)} className={styles.steps}>
        {isFirst && <p className={styles.dim}>{WORDS.by.agent}</p>}
        <Row title={text}>
          <ul className={styles.lines}>
            {steps.map((line, at) => (
              <li key={at} dir="auto">
                {line}
              </li>
            ))}
          </ul>
        </Row>
      </div>
    );
  }
  return (
    <div {...turnPlace(key)} className={styles.turn}>
      <Bubble by={by} {...(by === "agent" && isFirst ? { over: WORDS.by.agent } : {})}>
        {by === "you" && <Heard>{WORDS.by.you}</Heard>}
        {by === "you" ? <AsTyped>{text}</AsTyped> : <Said text={text} />}
        {cut && <p className={styles.dim}>{WORDS.cut}</p>}
      </Bubble>
    </div>
  );
}

/** Sent from here, and no turn of the conversation yet. */
function MyOwn({ mine, ...rest }: TurnsProps & { mine: Mine }) {
  const { sent, text } = mine;
  return (
    <>
      <div className={styles.turn}>
        <Bubble by="you">
          <Heard>{WORDS.by.you}</Heard>
          <AsTyped>{text ?? WORDS.yours[sent.kind]}</AsTyped>
        </Bubble>
      </div>
      <Line mine={mine} {...rest} />
    </>
  );
}

/** What became of it, under it. */
function Line({ mine: { sent, body, isLost }, state: { undoing, doing }, talking }: TurnsProps & { mine: Mine }) {
  const isWordless = sent.again && body === null;
  return (
    <div className={styles.line}>
      <Became sent={isWordless ? { ...sent, says: `${sent.says} ${WORDS.writeAgain}` } : sent} lost={isLost ? WORDS.lost : null} undoing={undoing === sent.id} onUndo={() => void talking.undo(sent.id)} />
      {sent.again && body !== null && (
        <Button disabled={doing !== null} onClick={() => void talking.again(sent.id)}>
          {WORDS.again}
        </Button>
      )}
    </div>
  );
}
