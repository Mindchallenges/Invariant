import { Button, useFocusHeld, useHost } from "../../../sdk";
import type { Choice, Conversation } from "../entities/contract";
import type { Talking, TalkingState } from "../use-cases/talking";
import styles from "./Foot.module.css";
import { Permission } from "./Permission";
import { Questions } from "./Questions";
import { Stop, Write } from "./Write";
import { WORDS, wordsOfUnsent } from "./words";

/** What everything needs that is written, picked or tapped at the foot. */
export interface FootProps {
  readonly now: Conversation;
  readonly state: TalkingState;
  readonly talking: Talking;
}

interface WholeFootProps extends FootProps {
  /** A choice of a permission was tapped: its sheet opens. */
  readonly onChoice: (choice: Choice) => void;
  /** Why the conversation is not there any more, or null. */
  readonly gone: string | null;
}

/** Where the user writes, or answers what is asked; where neither is possible, why. */
export function Foot(props: WholeFootProps) {
  // What had the keyboard may be gone with its tap: a field that was sent, a choice that was made.
  const held = useFocusHeld();
  return (
    <div {...held} className={styles.foot}>
      <Inside {...props} />
    </div>
  );
}

function Inside({ onChoice, gone, ...props }: WholeFootProps) {
  const { now, state } = props;
  const { asks, may, answer } = now;
  const { navigation } = useHost();
  if (gone !== null) {
    return (
      <>
        <Unsent draft={state.draft} />
        <Button onClick={() => navigation.go("")}>{WORDS.lines}</Button>
      </>
    );
  }
  const canAnswer = asks !== null && may.answer;
  return (
    <>
      {asks?.kind === "permission" && <Permission asks={asks} {...props} onChoice={onChoice} />}
      {asks?.kind === "question" && <Questions asks={asks} {...props} />}
      {!canAnswer && may.why_not !== null && <p>{may.why_not}</p>}
      <Fault state={state} />
      {!canAnswer && may.write && <Write {...props} isMain={answer === null} />}
      {!canAnswer && !may.write && (
        <>
          <Unsent draft={state.draft} />
          <Stop {...props} />
        </>
      )}
    </>
  );
}

/** Why the last tap came to nothing, or that nobody answered it yet. */
function Fault({ state: { fault, unsure } }: Pick<FootProps, "state">) {
  return (
    <div role="status" className={styles.fault}>
      {unsure && <p>{WORDS.unsureSent}</p>}
      {fault !== null && <p className={styles.bad}>{wordsOfUnsent(fault.why)}</p>}
    </div>
  );
}

/** What was typed and cannot be sent any more. It is not lost without a word. */
function Unsent({ draft }: { draft: string }) {
  return draft === "" ? null : (
    <div className={styles.unsent}>
      <p>{WORDS.unsent}</p>
      <blockquote className={styles.text} dir="auto">
        {draft}
      </blockquote>
    </div>
  );
}
