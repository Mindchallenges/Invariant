"use client";

import { useState, useSyncExternalStore } from "react";
import { Button, Sheet, Step, Technical, isDone, useBusy, useHost, usePasskey, useRunning, useSender, wordsOfProblem } from "../../../sdk";
import type { Detail, TrustedDevice } from "../entities/contract";
import { createRemoving } from "../use-cases/removing";
import styles from "./Change.module.css";
import { WORDS, wordsOfWhy } from "./words";

const SAID = WORDS.removing;

interface RemoveSheetProps {
  readonly device: TrustedDevice;
  /** There is no other one that could trust it again. */
  readonly isAlone: boolean;
  readonly technical: readonly Detail[];
  readonly onClose: () => void;
  readonly onChanged: () => void;
  /** The device in the hand is out. */
  readonly onOut: () => void;
}

/** One device out, at once and with no passkey. */
export function RemoveSheet({ device, isAlone, technical, onClose, onChanged, onOut }: RemoveSheetProps) {
  const { reader, clock, busy } = useHost();
  const [sender, passkey] = [useSender(), usePasskey()];
  const [removing] = useState(() => createRemoving({ device, reader, sender, clock, passkey, busy, onChanged, onOut }));
  useRunning(removing);
  const { plan, planning, unplanned, run, change, why, unsure } = useSyncExternalStore(removing.watch, removing.state, removing.state);
  const { here, name, leaves } = device;
  // Somebody took it out already: there is nothing left to say yes to.
  const gone = run === null && unplanned?.kind === "refused" && unplanned.status === 404 ? unplanned.says : null;
  const over = isDone(change) ? (change?.says ?? null) : gone;
  const waits = run !== null && !isDone(change);
  useBusy(waits);
  return (
    <Sheet over={here ? SAID.over : name} title={here ? SAID.titleHere : SAID.title} onClose={onClose}>
      <Step name={over === null ? "asks" : "over"}>
        {over !== null ? (
          <>
            <p role="status" className={styles.said}>
              {over}
            </p>
            <Button main onClick={onClose}>
              {WORDS.done}
            </Button>
          </>
        ) : (
          <>
            <p>{here ? SAID.saysHere(isAlone) : SAID.says}</p>
            {leaves !== null && <p>{leaves}</p>}
            <div role="status" className={styles.plan}>
              {why !== null && <p className={styles.bad}>{wordsOfWhy(why)}</p>}
              {unsure && <p className={styles.bad}>{WORDS.unsure}</p>}
              {why === null && unplanned !== null && <p className={styles.bad}>{wordsOfProblem(unplanned)}</p>}
              {plan !== null && plan.refused !== null && <p className={styles.bad}>{plan.refused}</p>}
            </div>
            <Button main disabled={waits || plan === null || plan.turn === null} onClick={() => void removing.remove()}>
              {waits || planning ? WORDS.wait : here ? SAID.removeHere : SAID.remove}
            </Button>
            <Button onClick={onClose}>{WORDS.goBack}</Button>
            {!here && <p>{SAID.free}</p>}
            {why !== null && <Technical details={technical} />}
          </>
        )}
      </Step>
    </Sheet>
  );
}
