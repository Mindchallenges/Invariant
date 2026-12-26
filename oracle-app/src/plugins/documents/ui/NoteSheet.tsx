"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import { Button, Choice, Choices, Field, Step, classes, useFocusHeld } from "../../../sdk";
import type { Note, Notes } from "../entities/contract";
import type { Draft } from "../entities/keeping";
import { wasLookedAt } from "../entities/note";
import type { NoteFault } from "../use-cases/notes";
import type { Noting, NotingFault, NotingState } from "../use-cases/noting";
import styles from "./Notes.module.css";
import { WORDS, wordsOfNotDone, wordsOfNotKept } from "./words";

const SAID = WORDS.notes;

/** Whether the same may be done once more and come out otherwise. */
const mayPass = ({ why }: NotingFault) => (why.kind === "refused" ? why.status === 503 : why.kind !== "too-long");

/** The project is gone from this Mac: nothing can be kept for it. */
const isOver = ({ way, why }: NotingFault) => way === "keep" && why.kind === "refused" && why.status === 404;

interface FootProps {
  /** What went wrong, if anything did. */
  readonly bad: string | null;
  /** What is happening now, in the buttons' place. */
  readonly doing: string | null;
  readonly children: ReactNode;
}

/** The buttons of a sheet, with why the last tap came to nothing above them. The keyboard stays with them. */
function Foot({ bad, doing, children }: FootProps) {
  const held = useFocusHeld();
  return (
    <div {...held} className={styles.foot}>
      <p role="status" className={classes(styles.status, doing === null && styles.bad)}>
        {doing ?? bad}
      </p>
      {doing === null && children}
    </div>
  );
}

interface WritingProps {
  readonly notes: Notes;
  readonly draft: Draft;
  readonly state: NotingState;
  readonly noting: Noting;
}

/** A note as it is written (board 12), or its words as they are changed. */
export function Writing({ notes, draft, state, noting }: WritingProps) {
  const [isAsking, setAsking] = useState(false);
  const [picked, setPicked] = useState<string | null>(null);
  const { doing, fault } = state;
  const { agents, becomes, why_not, why_no_agent } = notes;
  const field = useRef<HTMLElement>(null);
  const isRefused = (fault?.marks.length ?? 0) > 0;
  // The words that are marked are what is to be changed now.
  useEffect(() => {
    if (isRefused) field.current?.focus();
  }, [isRefused]);

  const isEmpty = draft.words.trim() === "";
  const isChange = draft.note !== null;
  const said = fault === null ? null : wordsOfNotKept(fault.why);
  const way = doing === "tell" ? SAID.sending : doing === "keep" ? SAID.keeping : null;
  // No sentence stands on the sheet twice.
  const foot = { bad: said === why_not || said === why_no_agent ? null : said, doing: way };
  const back = <Button onClick={noting.leave}>{WORDS.goBack}</Button>;

  if (isAsking && agents.length > 0 && !isChange) {
    const agent = agents.find(({ session }) => session === picked) ?? null;
    return (
      <Step name="which">
        <Choices rows question={SAID.which} picked={agent === null ? [] : [agent.session]} onPick={([one]) => setPicked(one ?? null)}>
          {agents.map(({ session, title }) => (
            <Choice key={session} value={session} title={title} />
          ))}
        </Choices>
        <Foot {...foot}>
          <Button main disabled={agent === null || isEmpty} onClick={() => agent !== null && void noting.tell(agent.session)}>
            {fault !== null && mayPass(fault) ? WORDS.tryAgain : SAID.sendIt}
          </Button>
          <Button onClick={() => setAsking(false)}>{WORDS.goBack}</Button>
        </Foot>
      </Step>
    );
  }

  const [first] = agents;
  const canKeep = isChange || becomes !== null;
  // Nobody would take it. What is typed already stays where it can be read.
  const isShut = !canKeep && first === undefined && isEmpty;
  const send = first !== undefined && (
    <Button main={!canKeep} disabled={isEmpty} onClick={() => (agents.length > 1 ? setAsking(true) : void noting.tell(first.session))}>
      {agents.length > 1 ? SAID.sendOne : SAID.send}
    </Button>
  );
  const now = isChange ? notes.notes.find(({ id }) => id === draft.note) : undefined;
  // An agent sorts it meanwhile, so its words are not to be changed any more.
  const isTaken = now !== undefined && !now.may.includes("change");
  const again = () => void (fault?.way === "tell" && first !== undefined ? noting.tell(first.session) : noting.keep());
  return (
    <Step name="write">
      <p>{SAID.on(draft.heading)}</p>
      {draft.quote !== "" && <blockquote className={styles.quote}>{draft.quote}</blockquote>}
      {!isShut && (
        <Field
          long
          label={SAID.wrong}
          value={draft.words}
          most={notes.most}
          marks={fault?.marks ?? []}
          onChange={noting.write}
          ref={field}
        />
      )}
      <p>{isChange ? (isTaken ? now.says : SAID.changed) : (becomes ?? why_not)}</p>
      {!canKeep && first === undefined && why_no_agent !== null && <p>{why_no_agent}</p>}
      <Foot {...foot}>
        {fault !== null && mayPass(fault) && (fault.way === "keep" || first !== undefined) ? (
          <Button main disabled={isEmpty} onClick={again}>
            {WORDS.tryAgain}
          </Button>
        ) : fault !== null && isOver(fault) ? null : isChange ? (
          !isTaken && (
            <Button main disabled={isEmpty} onClick={() => void noting.keep()}>
              {SAID.keep}
            </Button>
          )
        ) : (
          <>
            {canKeep && (
              <Button main disabled={isEmpty} onClick={() => void noting.keep()}>
                {SAID.add}
              </Button>
            )}
            {canKeep && first === undefined && why_no_agent !== null && <p>{why_no_agent}</p>}
            {send}
          </>
        )}
        {back}
      </Foot>
    </Step>
  );
}

interface TakingBackProps {
  readonly note: Note;
  readonly doing: string | null;
  readonly fault: NoteFault | null;
  readonly onYes: () => void;
  readonly onBack: () => void;
}

/** "Take it back" asks once. */
export function TakingBack({ note, doing, fault, onYes, onBack }: TakingBackProps) {
  const isOpen = note.may.includes("take_back");
  const failed = fault?.id === note.id ? wordsOfNotDone(fault.why) : null;
  return (
    <>
      <p className={styles.words}>{note.words}</p>
      <p>{!isOpen ? note.says : wasLookedAt(note) ? SAID.sorted : SAID.unsorted}</p>
      <Foot bad={failed === note.says ? null : failed} doing={doing === note.id ? SAID.doing : null}>
        {isOpen && (
          <Button main onClick={onYes}>
            {SAID.takeBack}
          </Button>
        )}
        <Button onClick={onBack}>{WORDS.goBack}</Button>
      </Foot>
    </>
  );
}
