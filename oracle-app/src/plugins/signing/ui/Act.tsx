import { useId } from "react";
import { Button, Line, Step, Warning, usePasskey } from "../../../sdk";
import type { Answered, Signoff } from "../entities/contract";
import { textsOf } from "../entities/draft";
import type { DecidingState } from "../use-cases/deciding";
import { Outcome } from "./Outcome";
import parts from "./parts.module.css";
import { WORDS, wordsOfUnanswered } from "./words";

/** The most letters of what the agent is told, as the Mac takes them. */
export const MOST_LETTERS = 280;

interface ActProps {
  readonly request: Signoff;
  readonly state: DecidingState;
  /** Called in the tap itself: a browser asks for a passkey nowhere else. */
  readonly onSign: () => void;
  readonly onDecline: () => void;
  /** A sheet is open that says for itself how its own sending went. */
  readonly quiet: boolean;
}

/** The yes and the no, or in their place what became of the request. */
export function Act(props: ActProps) {
  const { request, state } = props;
  return (
    <Step name={request.state === "open" ? "open" : "over"}>
      {request.state === "open" ? <Answer {...props} /> : <Over said={request.said} state={state} />}
    </Step>
  );
}

function Answer({ request, state: { doing, unsure, fault }, onSign, onDecline, quiet }: ActProps) {
  const passkey = usePasskey();
  const careful = useId();
  const { signing, ask, warning } = request;
  const canSign = signing.can && ask !== null && passkey.can();
  const waits = doing !== null;
  const decline = (
    <Button disabled={waits} onClick={onDecline}>
      {WORDS.decline}
    </Button>
  );
  const how = (
    <div role="status" className={parts.said}>
      {!quiet && unsure && doing?.what === "sign" && <p className={parts.bad}>{WORDS.unsure}</p>}
      {!quiet && fault?.deed.what === "sign" && <p className={parts.bad}>{wordsOfUnanswered(fault.why)}</p>}
    </div>
  );
  if (!canSign) {
    return (
      <section className={parts.block} aria-label={WORDS.atTheMac}>
        <h3 className={parts.heading}>{WORDS.atTheMac}</h3>
        <p className={parts.bad}>{signing.why_not ?? WORDS.noPasskeys}</p>
        <p>{WORDS.declineWorks}</p>
        <Line line={signing.line} button={WORDS.copy} />
        {decline}
      </section>
    );
  }
  return (
    <div className={parts.buttons}>
      {how}
      {warning !== null && <Warning id={careful} says={warning} />}
      <Button main disabled={waits} aria-describedby={careful} onClick={onSign}>
        {doing?.what === "sign" ? WORDS.wait : WORDS.sign}
      </Button>
      {decline}
    </div>
  );
}

/** The request is over, whoever answered it. What was typed and not sent is not lost without a word. */
function Over({ said, state: { answered, draft } }: { said: Answered | null; state: DecidingState }) {
  const unsent = answered === null ? textsOf(draft) : [];
  return (
    <section className={parts.block} role="status">
      {said !== null && (
        <>
          <p className={parts.dim}>{said.over}</p>
          <h3 className={parts.heading}>{said.title}</h3>
          <Outcome said={said} />
        </>
      )}
      {unsent.length > 0 && <p>{WORDS.unsent}</p>}
      {unsent.map((text) => (
        <blockquote key={text} className={parts.quoted}>
          {text}
        </blockquote>
      ))}
    </section>
  );
}
