import { Button, Field, Line, Sheet, Step, useBusy, wordsOfProblem } from "../../../sdk";
import type { NewKey, Signers } from "../entities/contract";
import { oneName } from "../entities/keys";
import type { Newest } from "../use-cases/newest";
import { useMaking } from "./desk";
import parts from "./parts.module.css";
import { WORDS, wordsOfUnmade } from "./words";

const SAID = WORDS.making;
/** The most letters of a name, as the Mac takes it. */
const MOST_LETTERS = 64;

interface MakeSheetProps {
  readonly signers: Signers;
  readonly newest: Newest<Signers>;
  readonly onClose: () => void;
}

/** A passkey for the device in hand, and then who has to say yes to it. */
export function MakeSheet({ signers: { here, keys }, newest, onClose }: MakeSheetProps) {
  const { making, state } = useMaking(newest);
  const { step, unprepared, fault, unsure, made } = state;
  const name = state.name ?? oneName(keys);
  const isMade = step === "made";
  useBusy(!isMade);
  const over = here.has ? SAID.canAlready : SAID.cannotYet;
  return (
    <Sheet over={isMade ? (made?.device ?? SAID.thisDevice) : over} title={isMade ? SAID.approveIt : SAID.title} onClose={onClose}>
      <Step name={isMade ? "made" : "make"}>
        {isMade ? (
          <Made made={made} onDone={onClose} />
        ) : (
          <>
            <p>{SAID.says}</p>
            <Field label={SAID.name} most={MOST_LETTERS} value={name} onChange={making.write} />
            <div role="status" className={parts.said}>
              {unprepared !== null && <p className={parts.bad}>{wordsOfProblem(unprepared)}</p>}
              {fault !== null && <p className={parts.bad}>{wordsOfUnmade(fault)}</p>}
              {unsure && <p className={parts.bad}>{SAID.unsure}</p>}
            </div>
            <div className={parts.buttons}>
              <Button main disabled={step !== "ready" || name.trim() === ""} onClick={() => void making.make(name)}>
                {step === "ready" ? SAID.title : WORDS.wait}
              </Button>
              <Button onClick={onClose}>{WORDS.goBack}</Button>
            </div>
          </>
        )}
      </Step>
    </Sheet>
  );
}

function Made({ made, onDone }: { made: NewKey | null; onDone: () => void }) {
  return (
    <>
      <p>
        {SAID.has} {made !== null && made.ask !== null && SAID.open(made.name)}
      </p>
      {made !== null && (
        <>
          <p>{made.ask === null ? SAID.onlyTheMac(made.name) : SAID.noOther}</p>
          <Line line={made.line} button={WORDS.copy} />
        </>
      )}
      <p>{SAID.ifNobody}</p>
      <Button main onClick={onDone}>
        {WORDS.done}
      </Button>
    </>
  );
}
