import { Button, Field, Sheet, Step } from "../../../sdk";
import type { Signoff } from "../entities/contract";
import type { Deciding, DecidingState } from "../use-cases/deciding";
import { MOST_LETTERS } from "./Act";
import { Outcome } from "./Outcome";
import parts from "./parts.module.css";
import { WORDS, wordsOfUnanswered } from "./words";

export type AnswerStep = "signed" | "declining" | "declined";

interface AnswerSheetProps {
  readonly step: AnswerStep;
  readonly request: Signoff;
  readonly state: DecidingState;
  readonly deciding: Deciding;
  readonly onClose: () => void;
  readonly onDone: () => void;
}

const SAID = WORDS.declining;

/** The no before it is said, and either answer after it. */
export function AnswerSheet({ step, request: { said }, state, deciding, onClose, onDone }: AnswerSheetProps) {
  const head = step === "declining" || said === null ? SAID : said;
  return (
    <Sheet over={head.over} title={head.title} onClose={onClose}>
      <Step name={step}>
        {step === "declining" || said === null ? (
          <Declining state={state} deciding={deciding} onBack={onClose} />
        ) : (
          <>
            <Outcome said={said} />
            <Button main onClick={onDone}>
              {WORDS.done}
            </Button>
          </>
        )}
      </Step>
    </Sheet>
  );
}

function Declining({ state: { draft, doing, unsure, fault }, deciding, onBack }: { state: DecidingState; deciding: Deciding; onBack: () => void }) {
  return (
    <>
      <p>{SAID.says}</p>
      <Field
        long
        most={MOST_LETTERS}
        label={SAID.note}
        hint={SAID.most(MOST_LETTERS)}
        value={draft.note}
        onChange={(text) => deciding.write(null, text)}
      />
      <div role="status" className={parts.said}>
        {unsure && <p className={parts.bad}>{WORDS.unsure}</p>}
        {fault !== null && <p className={parts.bad}>{wordsOfUnanswered(fault.why)}</p>}
      </div>
      <div className={parts.buttons}>
        <Button main disabled={doing !== null} onClick={() => void deciding.decline(null)}>
          {doing === null ? WORDS.decline : WORDS.wait}
        </Button>
        <Button onClick={onBack}>{WORDS.goBack}</Button>
      </div>
    </>
  );
}
