import { type ReactNode, useId } from "react";
import type { ChangeState } from "../../use-cases/change";
import { WORDS, wordsOfNotSigned } from "../words";
import { Button } from "./Button";
import { Heard } from "./Heard";
import styles from "./PasskeyStep.module.css";
import { Warning } from "./Warning";

const SAID = WORDS.passkey;

interface PasskeyStepProps {
  /** How the change stands (`createChange`). */
  readonly state: Pick<ChangeState, "run" | "change" | "signing" | "notSigned" | "unsure">;
  /** Called in the tap itself: a browser asks for a passkey nowhere else. */
  readonly onSign: () => void;
  readonly onBack: () => void;
  /** What the signature is for and what is kept of it, in the feature's own words. */
  readonly children?: ReactNode;
}

/** The passkey asked for a change, once for every feature that has one to sign (board 8). */
export function PasskeyStep({ state: { run, change, signing, notSigned, unsure }, onSign, onBack, children }: PasskeyStepProps) {
  const careful = useId();
  if (run === null) return null;
  // Asked inside the tap, so the button waits until the Mac has said what for.
  const isReady = change?.state === "asks" && (signing === "ready" || signing === "not-signed");
  return (
    <>
      <div className={styles.wanted}>
        <p className={styles.dim}>{run.where}</p>
        <p className={styles.dim}>
          <Heard>{SAID.before} </Heard>
          <s>{run.was}</s>
        </p>
        <p className={styles.new}>
          <Heard>{SAID.after} </Heard>
          {run.becomes}
        </p>
      </div>
      {children}
      <div role="status" className={styles.said}>
        {unsure && <p>{SAID.unsure}</p>}
        {notSigned !== null && <p>{wordsOfNotSigned(notSigned)}</p>}
      </div>
      {run.warning !== null && <Warning id={careful} says={run.warning} />}
      <div className={styles.buttons}>
        <Button main disabled={!isReady} aria-describedby={careful} onClick={onSign}>
          {isReady ? SAID.use : SAID.wait}
        </Button>
        <Button onClick={onBack}>{SAID.goBack}</Button>
      </div>
    </>
  );
}
