import { type ReactNode, useId } from "react";
import { Button, type ChangeState, Line, PasskeyStep, Step, Warning, usePasskey, wordsOfProblem } from "../../../sdk";
import type { Change, Planned } from "../entities/contract";
import { pressOf } from "../entities/press";
import styles from "./Change.module.css";
import { Lock } from "./Lock";
import { WORDS, wordsOfWhy } from "./words";

interface PlanProps {
  readonly state: ChangeState;
  readonly onSave: () => void;
  /** It was typed, so what the Mac read in it is said again. */
  readonly isTyped?: boolean;
  /** The lock beside why it asks, where the choices are too far up to be seen with it. */
  readonly hasLock?: boolean;
  /** What the button says that asks for the passkey. */
  readonly signs?: string;
  /** What can go wrong whatever is filled in, so it is said before there is a plan. */
  readonly warning?: string | null;
  /** The id of the warning, where it stands further up already. */
  readonly warnedBy?: string;
}

/** What is picked would do this, and the one button for it (board 7). It stands in a form, which sends what is free. */
export function Plan({ state, onSave, isTyped = false, hasLock = false, signs = WORDS.sign, warning = null, warnedBy }: PlanProps) {
  const passkey = usePasskey();
  const [reason, own] = [useId(), useId()];
  const careful = warnedBy ?? own;
  const { plan, unplanned, why, run, unsure } = state;
  const warned = plan === null ? warning : plan.warning;
  const press = run === null ? pressOf(plan, state.planning, passkey.can()) : "wait";
  return (
    <>
      <div role="status" className={styles.plan}>
        {why !== null && <p className={styles.bad}>{wordsOfWhy(why)}</p>}
        {unsure && <p className={styles.bad}>{WORDS.unsure}</p>}
        {unplanned !== null && <p className={styles.bad}>{wordsOfProblem(unplanned)}</p>}
        {plan !== null && (
          <>
            {plan.refused !== null && <p className={styles.bad}>{plan.refused}</p>}
            {plan.refused === null && isTyped && plan.becomes !== null && <p>{WORDS.becomes(plan.becomes)}</p>}
            {plan.steps.map(
              ({ name, refused }) => refused !== null && <p key={name}>{WORDS.leftOut(name, refused)}</p>,
            )}
            {plan.says !== null && (
              <p className={styles.reason}>
                {hasLock && <Lock says={null} />}
                <span id={reason}>{plan.says}</span>
              </p>
            )}
          </>
        )}
      </div>
      {warnedBy === undefined && warned !== null && <Warning id={careful} says={warned} />}
      {press === "wait" && (
        <Button main disabled>
          {WORDS.wait}
        </Button>
      )}
      {press === "save" && (
        <Button main submit>
          {WORDS.save}
        </Button>
      )}
      {press === "sign" && (
        <Button main aria-describedby={`${careful} ${reason}`} onClick={onSave}>
          {signs}
        </Button>
      )}
      {press === "at-the-mac" && plan !== null && plan.signing !== null && <AtTheMac signing={plan.signing} />}
    </>
  );
}

/** In place of the button where no passkey can be asked for. */
export function AtTheMac({ signing: { why_not, line } }: { signing: NonNullable<Planned["signing"]> }) {
  return (
    <div className={styles.plan}>
      <p className={styles.bad}>{why_not ?? WORDS.noPasskeys}</p>
      <p>{WORDS.atTheMac}</p>
      <Line line={line} />
    </div>
  );
}

interface SignatureProps {
  readonly state: ChangeState;
  readonly onSign: () => void;
  readonly onBack: () => void;
  /** What the signature is for, and all else that is said with it. */
  readonly children: ReactNode;
}

/** The passkey for what is typed on several lines, and how it goes on. Once it is signed there is no way back. */
export function Signature({ state, onSign, onBack, children }: SignatureProps) {
  const { change, signing } = state;
  const isSigned = signing === "signed";
  const how = change?.state === "working" ? change.says : null;
  return (
    <Step name={isSigned ? "write" : "sign"}>
      {isSigned ? (
        <>
          <p role="status">{how}</p>
          <Button main disabled>
            {WORDS.wait}
          </Button>
        </>
      ) : (
        <div className={styles.signature}>
          <PasskeyStep state={state} onSign={onSign} onBack={onBack}>
            {children}
            <p role="status" className={styles.how}>
              {how}
            </p>
          </PasskeyStep>
        </div>
      )}
    </Step>
  );
}

/** What came of it. */
export function After({ change, onDone }: { change: Change; onDone: () => void }) {
  return (
    <>
      <div role="status" className={styles.plan}>
        <p className={styles.said}>{change.says}</p>
        {change.holds !== null && <p>{change.holds}</p>}
        {change.steps.map(({ name, ok, why }) => !ok && <p key={name} className={styles.bad}>{WORDS.notChanged(name, why)}</p>)}
      </div>
      <Button main onClick={onDone}>
        {WORDS.done}
      </Button>
    </>
  );
}

/** Which of the three it shows now: what is picked, the passkey, or what came of it. */
export type StepName = "pick" | "sign" | "done";

export function stepOf({ run, change }: Pick<ChangeState, "run" | "change">): StepName {
  if (change?.state === "done") return "done";
  return run?.locked === true ? "sign" : "pick";
}
