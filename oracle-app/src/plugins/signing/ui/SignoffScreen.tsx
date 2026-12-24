"use client";

import { useEffect, useRef, useState } from "react";
import { Button, Card, Technical, Ways, agoOf, useHost, useNow, useQuery, wordsOfProblem } from "../../../sdk";
import type { Signoff, Way } from "../entities/contract";
import type { Deciding, DecidingState } from "../use-cases/deciding";
import { Act, MOST_LETTERS } from "./Act";
import { AnswerSheet, type AnswerStep } from "./AnswerSheet";
import { Asked } from "./Asked";
import { Back } from "./Back";
import styles from "./SignoffScreen.module.css";
import { useDeciding } from "./desk";
import parts from "./parts.module.css";
import { WORDS, wordsOfLeft, wordsOfUnanswered } from "./words";

/** One request to sign something, whole (board 19). The address says which. */
export function SignoffScreen() {
  const query = useQuery();
  if (query === null) return <p role="status">{WORDS.reading}</p>;
  const { id } = query;
  // Another request is another desk: nothing of one is ever sent to the other.
  return id === undefined ? <NoRequest /> : <OneRequest key={id} id={id} />;
}

/** The address names none. What is open stands among the calls on the lines, so it leads there. */
function NoRequest() {
  const { navigation } = useHost();
  useEffect(() => navigation.instead(""), [navigation]);
  return <p role="status">{WORDS.toLines}</p>;
}

function OneRequest({ id }: { id: string }) {
  const { deciding, state } = useDeciding(id);
  const { navigation } = useHost();
  const { request, problem } = state;
  if (request === null) {
    return (
      <Card title={WORDS.signoff}>
        <p role="status">{problem === null ? WORDS.reading : wordsOfProblem(problem)}</p>
        {problem?.kind === "refused" && <Button onClick={() => navigation.go("")}>{WORDS.lines}</Button>}
      </Card>
    );
  }
  return <Whole request={request} state={state} deciding={deciding} />;
}

interface WholeProps {
  readonly request: Signoff;
  readonly state: DecidingState;
  readonly deciding: Deciding;
}

function Whole({ request, state, deciding }: WholeProps) {
  const { navigation } = useHost();
  const [isDeclining, setDeclining] = useState(false);
  /** The sheet of the answer was put away. What became of it still stands on the screen. */
  const [isRead, setRead] = useState(false);
  const isOpen = request.state === "open";
  const step = stepOf(state, isDeclining && isOpen, isRead);
  /** Over, and nothing beside it: the technical details would stand alone at the right of a Mac's screen. */
  const isAlone = !isOpen && wayTaken(state) === null;
  const technical = <Technical details={request.technical} />;
  const wayOut = () => {
    setDeclining(false);
    setRead(state.answered !== null);
    deciding.forgive();
  };
  return (
    <article className={styles.screen}>
      <Back screen="">{WORDS.allLines}</Back>
      <div className={styles.columns}>
        <div className={styles.column}>
          <Asked request={request} />
          <Act request={request} state={state} onSign={() => void deciding.sign()} onDecline={() => setDeclining(true)} quiet={step !== null} />
          {isAlone && technical}
        </div>
        {!isAlone && (
          <div className={styles.column}>
            <Others state={state} deciding={deciding} isOpen={isOpen} />
            {isOpen && <Means ends={request.ends} />}
            {technical}
          </div>
        )}
      </div>
      {step !== null && (
        <AnswerSheet
          step={step}
          request={request}
          state={state}
          deciding={deciding}
          onClose={wayOut}
          onDone={() => navigation.go("")}
        />
      )}
    </article>
  );
}

/** Which sheet lies over the screen, if any. Asking for another way has none: its own row says it. */
function stepOf({ answered }: DecidingState, isDeclining: boolean, isRead: boolean): AnswerStep | null {
  if (answered === null) return isDeclining ? "declining" : null;
  if (isRead || (answered.what === "decline" && answered.way !== null)) return null;
  return answered.what === "sign" ? "signed" : "declined";
}

/** The way that was asked for here. */
const wayTaken = ({ answered }: DecidingState) => (answered?.what === "decline" ? answered.way : null);

/** The other ways, for as long as one can be asked for, and after one was asked for here. */
function Others({ state, deciding, isOpen }: Omit<WholeProps, "request"> & { isOpen: boolean }) {
  const { request, others, draft, doing, unsure, fault } = state;
  const taken = wayTaken(state);
  if (others === null || (!isOpen && taken === null)) return null;
  const isAbout = ({ id }: Way, deed: DecidingState["doing"]) => deed?.what === "decline" && deed.way === id;
  const instead = (way: Way) => {
    if (isOpen) return null;
    return way.id === taken ? <Taken way={way} next={request?.said?.says[0] ?? ""} /> : <p>{WORDS.over}</p>;
  };
  const status = (way: Way) => {
    if (unsure && isAbout(way, doing)) return WORDS.unsure;
    return fault !== null && isAbout(way, fault.deed) ? wordsOfUnanswered(fault.why) : null;
  };
  return (
    <Ways
      title={WORDS.ways}
      ways={others}
      button={WORDS.instead}
      more={draft.more}
      onMore={({ id }, text) => deciding.write(id, text)}
      onTake={({ id }) => void deciding.decline(id)}
      waits={doing !== null}
      instead={instead}
      status={status}
      example={WORDS.example}
      most={MOST_LETTERS}
    />
  );
}

/** What stands in the place of the button that was tapped. It has the keyboard, for that button is gone. */
function Taken({ way, next }: { way: Way; next: string }) {
  const said = useRef<HTMLParagraphElement>(null);
  useEffect(() => said.current?.focus(), []);
  return (
    <p ref={said} tabIndex={-1} className={styles.taken}>
      {WORDS.askedInstead(way.title, next)}
    </p>
  );
}

const MINUTE = 60_000;

function Means({ ends }: { ends: number }) {
  const now = useNow(useHost().clock, MINUTE);
  // How long it has left is how long ago now will be when it ends. An exported page knows no time.
  const left = now === 0 ? null : wordsOfLeft(agoOf(now / 1000, ends * 1000));
  return (
    <section className={styles.means}>
      <h2 className={styles.heading}>{WORDS.means}</h2>
      <p className={parts.dim}>{WORDS.ifSigned}</p>
      <p className={parts.dim}>{WORDS.ifDeclined}</p>
      <p className={parts.dim}>{WORDS.ifNeither(left)}</p>
    </section>
  );
}
