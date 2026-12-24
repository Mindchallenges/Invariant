"use client";

import { type ReactNode, useId, useLayoutEffect, useRef, useState, useSyncExternalStore } from "react";
import {
  Box,
  Button,
  Heard,
  Sheet,
  Technical,
  Warning,
  createKept,
  useBusy,
  useHost,
  usePasskey,
  useRunning,
  useSender,
  wordsOfProblem,
} from "../../../sdk";
import type { Planned, Setting } from "../entities/contract";
import { standingOf } from "../entities/draft";
import { pressOf } from "../entities/press";
import { type Changing, type ChangingState, createChanging } from "../use-cases/changing";
import { Controls } from "./Controls";
import { Door, isDoor } from "./Door";
import { Line } from "./Line";
import styles from "./SettingSheet.module.css";
import { WORDS, wordsOfNotSigned, wordsOfWhy } from "./words";

/** What is picked and not saved outlives a reload of this tab, of one setting at a time. */
const KEPT = createKept("oracle.setting");

interface SettingSheetProps {
  readonly project: string;
  readonly settingKey: string;
  readonly onClose: () => void;
  /** A setting has changed, so what lists them should look again. */
  readonly onChanged: () => void;
}

/** One setting over the list: its choices, the passkey, and what came of it (boards 6 to 8). */
export function SettingSheet({ project, settingKey, onClose, onChanged }: SettingSheetProps) {
  const { reader, clock, busy } = useHost();
  const [sender, passkey] = [useSender(), usePasskey()];
  const [changing] = useState(() =>
    createChanging({ project, key: settingKey, reader, sender, clock, passkey, busy, kept: KEPT, onChanged }),
  );
  useRunning(changing);
  const state = useSyncExternalStore(changing.watch, changing.state, changing.state);
  useBusy(state.draft !== null || state.run !== null);
  const close = () => {
    changing.leave();
    onClose();
  };
  const { setting, problem } = state;
  if (setting === null) {
    return (
      <Sheet title={WORDS.tab} onClose={close}>
        <p role="status">{problem === null ? WORDS.opening : wordsOfProblem(problem)}</p>
      </Sheet>
    );
  }
  return (
    <Sheet over={setting.name} title={setting.title} onClose={close}>
      <Step name={stepOf(state)}>
        <Now state={state} setting={setting} changing={changing} onClose={close} />
      </Step>
    </Sheet>
  );
}

type StepName = "pick" | "sign" | "done";

function stepOf({ run, change }: ChangingState): StepName {
  if (change?.state === "done") return "done";
  return run?.locked === true ? "sign" : "pick";
}

/** What takes the place of the step before it takes the keyboard too, so that
 * nobody is left on a button that is gone. */
function Step({ name, children }: { name: StepName; children: ReactNode }) {
  const step = useRef<HTMLDivElement>(null);
  const shown = useRef(name);
  useLayoutEffect(() => {
    if (shown.current !== name) step.current?.focus();
    shown.current = name;
  }, [name]);
  return (
    <div ref={step} tabIndex={-1} className={styles.step}>
      {children}
    </div>
  );
}

interface NowProps {
  readonly state: ChangingState;
  readonly setting: Setting;
  readonly changing: Changing;
  readonly onClose: () => void;
}

function Now(props: NowProps) {
  const { state } = props;
  switch (stepOf(state)) {
    case "done":
      return <After {...props} />;
    case "sign":
      return state.run === null ? null : <PasskeyStep {...props} run={state.run} />;
    case "pick":
      return <Pick {...props} />;
  }
}

// -- boards 6 and 7 ------------------------------------------------------------------

function Pick({ state, setting, changing }: NowProps) {
  const draft = state.draft ?? standingOf(setting);
  if (isDoor(setting)) return <Door setting={setting} />;
  if (setting.by === "nothing") {
    return (
      <>
        <p>{setting.says}</p>
        <p>
          {WORDS.stands} <strong>{setting.value}</strong>
        </p>
        {setting.fixed !== null && <p>{setting.fixed}</p>}
        <Origin setting={setting} />
      </>
    );
  }
  return (
    <form
      className={styles.step}
      onSubmit={(event) => {
        event.preventDefault();
        // The button and Return in a field save what is free. What is signed gets a tap of its own.
        if (state.plan?.locked === false) void changing.save();
      }}
    >
      <Controls setting={setting} value={draft.value} onPick={changing.pick} onWrite={changing.write} />
      {setting.everywhere !== null && (
        <Box on={draft.everywhere} onChange={changing.everywhere}>
          {setting.everywhere}
        </Box>
      )}
      <Plan state={state} setting={setting} changing={changing} />
      <Origin setting={setting} />
    </form>
  );
}

/** What the draft would do, and the one button for it. */
function Plan({ state, setting, changing }: Omit<NowProps, "onClose">) {
  const passkey = usePasskey();
  const [reason, careful] = [useId(), useId()];
  const { plan, unplanned, why, run, unsure } = state;
  const press = run === null ? pressOf(plan, state.planning, passkey.can()) : "wait";
  const isTyped = setting.by !== "choices" && setting.by !== "several";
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
              <p id={reason} className={styles.reason}>
                {plan.says}
              </p>
            )}
          </>
        )}
      </div>
      {plan !== null && plan.warning !== null && <Warning id={careful} says={plan.warning} />}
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
        <Button main aria-describedby={`${careful} ${reason}`} onClick={() => void changing.save()}>
          {WORDS.sign}
        </Button>
      )}
      {press === "at-the-mac" && plan !== null && plan.signing !== null && (
        <AtTheMac why={plan.signing.why_not} line={plan.signing.line} />
      )}
    </>
  );
}

/** In place of the button where no passkey can be asked for. */
function AtTheMac({ why, line }: { why: string | null; line: string }) {
  return (
    <div className={styles.plan}>
      <p className={styles.bad}>{why ?? WORDS.noPasskeys}</p>
      <p>{WORDS.atTheMac}</p>
      <Line line={line} />
    </div>
  );
}

/** Where the value comes from, whose word it rests on, and its key. */
function Origin({ setting: { source, allowed, technical } }: { setting: Setting }) {
  return (
    <div className={styles.origin}>
      <p>{source}</p>
      {allowed !== null && <p>{allowed}</p>}
      <Technical details={technical} />
    </div>
  );
}

// -- board 8, and after it ---------------------------------------------------------------

function PasskeyStep({ state, changing, run }: NowProps & { run: Planned }) {
  const careful = useId();
  const { change, signing, notSigned, unsure } = state;
  // Asked inside the tap, so the button waits until the Mac has said what for.
  const isReady = change?.state === "asks" && (signing === "ready" || signing === "not-signed");
  return (
    <>
      <div className={styles.wanted}>
        <p className={styles.dim}>{run.where}</p>
        <p className={styles.dim}>
          <Heard>{WORDS.before} </Heard>
          <s>{run.was}</s>
        </p>
        <p className={styles.new}>
          <Heard>{WORDS.after} </Heard>
          {run.becomes}
        </p>
      </div>
      <p>{WORDS.kept}</p>
      <div role="status" className={styles.plan}>
        {unsure && <p className={styles.bad}>{WORDS.unsure}</p>}
        {notSigned !== null && <p className={styles.bad}>{wordsOfNotSigned(notSigned)}</p>}
      </div>
      {run.warning !== null && <Warning id={careful} says={run.warning} />}
      <div className={styles.buttons}>
        <Button main disabled={!isReady} aria-describedby={careful} onClick={() => void changing.sign()}>
          {isReady ? WORDS.usePasskey : WORDS.wait}
        </Button>
        <Button onClick={changing.goBack}>{WORDS.goBack}</Button>
      </div>
    </>
  );
}

function After({ state: { change }, onClose }: NowProps) {
  if (change === null) return null;
  return (
    <>
      <div role="status" className={styles.plan}>
        <p className={styles.said}>{change.says}</p>
        {change.holds !== null && <p>{change.holds}</p>}
        {change.steps.map(({ name, ok, why }) => !ok && <p key={name} className={styles.bad}>{WORDS.notChanged(name, why)}</p>)}
      </div>
      <Button main onClick={onClose}>
        {WORDS.done}
      </Button>
    </>
  );
}
