import { type Begins, Button, type ChangeState, Sheet, Step, isDone, useBusy, usePasskey, wordsOfNotSigned, wordsOfProblem } from "../../../sdk";
import type { Signers, SigningKey } from "../entities/contract";
import { heldHere } from "../entities/keys";
import type { Newest } from "../use-cases/newest";
import { useRemoving } from "./desk";
import parts from "./parts.module.css";
import { WORDS, nameOf } from "./words";

const SAID = WORDS.removing;

interface RemoveSheetProps {
  readonly signing: SigningKey;
  readonly keys: readonly SigningKey[];
  readonly newest: Newest<Signers>;
  readonly onClose: () => void;
}

/** One passkey taken away: what that means, who has to sign it, and what came of it. */
export function RemoveSheet(props: RemoveSheetProps) {
  // The Mac is not asked for what this browser could not sign.
  return usePasskey().can() ? <Removal {...props} /> : <Elsewhere {...props} />;
}

function Elsewhere({ signing, onClose }: RemoveSheetProps) {
  return (
    <Sheet over={nameOf(signing)} title={SAID.title} onClose={onClose}>
      <p>{SAID.says}</p>
      <p className={parts.bad}>
        {WORDS.noPasskeys} {SAID.elsewhere}
      </p>
      <Button onClick={onClose}>{WORDS.goBack}</Button>
    </Sheet>
  );
}

function Removal({ signing, keys, newest, onClose }: RemoveSheetProps) {
  const { removing, state } = useRemoving(newest, signing.signer);
  const isOver = isDone(state.change);
  useBusy(!isOver);
  const close = () => {
    removing.leave();
    onClose();
  };
  return (
    <Sheet over={nameOf(signing)} title={isOver ? SAID.done : SAID.title} onClose={close}>
      <Step name={isOver ? "done" : "sign"}>
        {isOver ? (
          <>
            <p>{SAID.after}</p>
            <Button main onClick={close}>
              {WORDS.done}
            </Button>
          </>
        ) : (
          <>
            <p>{SAID.says}</p>
            <p>
              {heldHere(keys, signing.signer) ? SAID.thisOneCan : SAID.another} {WORDS.signers.onlyOne}
            </p>
            <div role="status" className={parts.said}>
              <How state={state} />
            </div>
            <div className={parts.buttons}>
              {state.why === null ? (
                <Button main disabled={!isReady(state)} onClick={() => void removing.sign()}>
                  {isReady(state) ? SAID.sign : WORDS.wait}
                </Button>
              ) : (
                <Button main onClick={removing.again}>
                  {SAID.again}
                </Button>
              )}
              <Button onClick={close}>{WORDS.goBack}</Button>
            </div>
          </>
        )}
      </Step>
    </Sheet>
  );
}

/** Asked inside the tap, so the button waits until the Mac has said what for. */
const isReady = ({ change, signing }: ChangeState<Begins>) =>
  change?.state === "asks" && change.ask !== null && (signing === "ready" || signing === "not-signed");

/** How it goes, where there is something to say. */
function How({ state: { why, unsure, notSigned } }: { state: ChangeState<Begins> }) {
  return (
    <>
      {unsure && <p className={parts.bad}>{SAID.unsure}</p>}
      {notSigned !== null && <p className={parts.bad}>{wordsOfNotSigned(notSigned)}</p>}
      {why !== null && <p className={parts.bad}>{wordsOfWhy(why)}</p>}
    </>
  );
}

function wordsOfWhy(why: NonNullable<ChangeState["why"]>): string {
  switch (why.kind) {
    case "not-done":
      return why.says;
    case "not-arrived":
      return SAID.notArrived;
    default:
      return wordsOfProblem(why);
  }
}
