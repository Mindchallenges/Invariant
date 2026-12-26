"use client";

import { useEffect, useId, useState, useSyncExternalStore } from "react";
import {
  Button,
  Line,
  Sheet,
  Step,
  Warning,
  isDone,
  useBusy,
  useHost,
  useNow,
  usePasskey,
  useRunning,
  useSender,
  wordsOfNotSigned,
  wordsOfProblem,
} from "../../../sdk";
import type { DeviceCode } from "../entities/contract";
import { type Trusting, type TrustingState, createTrusting } from "../use-cases/trusting";
import { AtTheMac } from "./Change";
import change from "./Change.module.css";
import styles from "./Rules.module.css";
import { WORDS, wordsOfFault, wordsOfWhy } from "./words";

const SAID = WORDS.trusting;

interface TrustSheetProps {
  readonly onClose: () => void;
  /** A device more is trusted, so what lists them should look again. */
  readonly onChanged: () => void;
}

/** One device more: the passkey first, then a link and a code for as long as they work (board 29). */
export function TrustSheet({ onClose, onChanged }: TrustSheetProps) {
  const { reader, clock, busy } = useHost();
  const [sender, passkey] = [useSender(), usePasskey()];
  const [trusting] = useState(() => createTrusting({ reader, sender, clock, passkey, busy, onChanged }));
  useRunning(trusting);
  // However the sheet is left, the code goes with it, and nothing is asked of the passkey any more.
  useEffect(() => trusting.leave, [trusting]);
  const state = useSyncExternalStore(trusting.watch, trusting.state, trusting.state);
  const { code, lost } = state;
  const over = lost ?? (code !== null && code.state !== "open" ? code.says : null);
  const isOpen = code?.state === "open" && over === null;
  const step = over !== null ? "over" : isOpen ? "code" : "asks";
  useBusy(over === null);
  return (
    <Sheet over={isOpen ? <Left ends={code.ends} /> : undefined} title={isOpen ? SAID.open : SAID.title} onClose={onClose}>
      <Step name={step}>
        {step === "asks" && <Asks state={state} trusting={trusting} onBack={onClose} />}
        {isOpen && <Open code={code} state={state} trusting={trusting} />}
        {over !== null && (
          <>
            <p role="status" className={change.said}>
              {over}
            </p>
            <Button main onClick={onClose}>
              {WORDS.done}
            </Button>
          </>
        )}
      </Step>
    </Sheet>
  );
}

interface AsksProps {
  readonly state: TrustingState;
  readonly trusting: Trusting;
  readonly onBack: () => void;
}

/** The passkey is asked for on the sheet itself, in the one tap that says yes. */
function Asks({ state, trusting, onBack }: AsksProps) {
  const passkey = usePasskey();
  const careful = useId();
  const { plan, unplanned, run, change: now, why, unsure, signing, notSigned, problem } = state;
  const said = run ?? plan;
  const cannot = said !== null && said.signing !== null && (!said.signing.can || !passkey.can()) ? said.signing : null;
  // Asked inside the tap, so the button waits until the Mac has said what for.
  const isReady = now?.state === "asks" && (signing === "ready" || signing === "not-signed");
  const canAskAgain = run === null && why !== null && plan !== null && plan.turn !== null;
  const isMade = isDone(now);
  const isSigned = signing === "signed" || isMade;
  return (
    <>
      <p>{SAID.says}</p>
      <div role="status" className={change.plan}>
        {why !== null && <p className={change.bad}>{wordsOfWhy(why)}</p>}
        {unsure && <p className={change.bad}>{WORDS.unsure}</p>}
        {notSigned !== null && <p className={change.bad}>{wordsOfNotSigned(notSigned)}</p>}
        {why === null && unplanned !== null && <p className={change.bad}>{wordsOfProblem(unplanned)}</p>}
        {plan !== null && plan.refused !== null && <p className={change.bad}>{plan.refused}</p>}
        {isMade && problem !== null && <p className={change.bad}>{wordsOfProblem(problem)}</p>}
        {now?.state === "working" && <p>{now.says}</p>}
      </div>
      {said !== null && said.warning !== null && <Warning id={careful} says={said.warning} />}
      {cannot !== null ? (
        <AtTheMac signing={cannot} />
      ) : (
        <Button
          main
          disabled={!isReady && !canAskAgain}
          aria-describedby={careful}
          onClick={() => (canAskAgain ? trusting.again() : void trusting.sign())}
        >
          {isReady || canAskAgain ? SAID.usePasskey : WORDS.wait}
        </Button>
      )}
      {!isSigned && <Button onClick={onBack}>{WORDS.goBack}</Button>}
    </>
  );
}

/** For how long the code works, counted down. */
function Left({ ends }: Pick<DeviceCode, "ends">) {
  const { clock } = useHost();
  const now = useNow(clock);
  return now === 0 || ends === null ? null : SAID.left(Math.ceil(ends - now / 1000));
}

interface OpenProps extends Pick<AsksProps, "state" | "trusting"> {
  readonly code: DeviceCode;
}

function Open({ code: { code, link, says }, state: { problem, fault, stopping }, trusting }: OpenProps) {
  return (
    <>
      <p>{says}</p>
      <p className={styles.code}>{code}</p>
      {link !== null && <Line main line={link} button={SAID.copy} />}
      <div role="status" className={change.plan}>
        {fault !== null && <p className={change.bad}>{wordsOfFault(fault)}</p>}
        {fault === null && problem !== null && <p className={change.bad}>{wordsOfProblem(problem)}</p>}
      </div>
      <Button disabled={stopping} onClick={() => void trusting.end()}>
        {stopping ? WORDS.wait : SAID.stop}
      </Button>
      <p>{SAID.alone}</p>
    </>
  );
}
