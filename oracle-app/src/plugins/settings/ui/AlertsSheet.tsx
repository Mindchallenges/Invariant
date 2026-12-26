"use client";

import { useState, useSyncExternalStore } from "react";
import { Button, Sheet, Step, useHost, useRunning, useSender, wordsOfProblem } from "../../../sdk";
import { createBrowserAlerts } from "../adapters/alerts";
import type { Alerts } from "../entities/contract";
import { type Alerting, type AlertingState, type StandingHere, createAlerting, standingHere } from "../use-cases/alerting";
import styles from "./Change.module.css";
import { WORDS, wordsOfFault } from "./words";

const SAID = WORDS.alerts;

interface AlertsSheetProps {
  readonly onClose: () => void;
  /** They are on or off now, so the row that says it should look again. */
  readonly onChanged: () => void;
}

/** The alerts of the device in hand, followed for as long as something shows them. */
export function useAlerting(onChanged: () => void): readonly [Alerting, AlertingState] {
  const { reader, clock, busy } = useHost();
  const sender = useSender();
  const [alerting] = useState(() => createAlerting({ reader, sender, clock, busy, browser: createBrowserAlerts(), onChanged }));
  useRunning(alerting);
  return [alerting, useSyncExternalStore(alerting.watch, alerting.state, alerting.state)];
}

export function AlertsSheet({ onClose, onChanged }: AlertsSheetProps) {
  const [alerting, state] = useAlerting(onChanged);
  return <AlertsOver alerting={alerting} state={state} onClose={onClose} />;
}

interface AlertsOverProps extends Pick<AlertsSheetProps, "onClose"> {
  readonly alerting: Alerting;
  readonly state: AlertingState;
}

/** How they stand, on or off, and a test. No other device changes. */
export function AlertsOver({ alerting, state, onClose }: AlertsOverProps) {
  const standing = standingHere(state);
  return (
    <Sheet over={SAID.over} title={SAID.title} onClose={onClose}>
      <Step name={standing.step}>
        <p>{SAID.about}</p>
        {state.alerts === null || standing.step === "unread" || state.problem?.kind === "refused" ? (
          <p role="status">{state.problem === null ? WORDS.opening : wordsOfProblem(state.problem)}</p>
        ) : (
          <Standing alerts={state.alerts} standing={standing} state={state} alerting={alerting} />
        )}
      </Step>
    </Sheet>
  );
}

/** What came of the last tap on them. */
export const Came = ({ fault, sent }: Pick<AlertingState, "fault" | "sent">) => (
  <div role="status" className={styles.plan}>
    {fault !== null && <p className={styles.bad}>{wordsOfFault(fault)}</p>}
    {sent && <p>{SAID.sent}</p>}
  </div>
);

interface StandingProps {
  readonly alerts: Alerts;
  readonly standing: StandingHere;
  readonly state: AlertingState;
  readonly alerting: Alerting;
}

function Standing({ alerts, standing, state: { doing, fault, sent }, alerting }: StandingProps) {
  const isOn = standing.step === "on";
  const waits = doing !== null;
  // Where the Mac says why none can be had, the browser was not in the way, and may not be able to tell.
  const hasLetGo = alerts.on && !isOn && !("says" in standing);
  return (
    <>
      <p>{hasLetGo ? SAID.letGo : alerts.says}</p>
      <Came fault={standing.step === "cannot" ? null : fault} sent={sent} />
      {standing.step === "cannot" ? (
        <p>{"says" in standing ? standing.says : SAID.cannot[standing.why]}</p>
      ) : (
        // In the tap itself: a browser asks nowhere else whether they may come.
        <Button main={!isOn} disabled={waits} onClick={() => void (isOn ? alerting.turnOff() : alerting.turnOn())}>
          {waits && doing !== "test" ? WORDS.wait : isOn ? SAID.turnOff : SAID.turnOn}
        </Button>
      )}
      {isOn && alerts.why_not !== null && <p>{alerts.why_not}</p>}
      {isOn && alerts.why_not === null && (
        <Button disabled={waits} onClick={() => void alerting.test()}>
          {doing === "test" ? WORDS.wait : SAID.test}
        </Button>
      )}
    </>
  );
}
