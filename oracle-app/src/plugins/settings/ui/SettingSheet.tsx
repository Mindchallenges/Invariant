"use client";

import { useState, useSyncExternalStore } from "react";
import {
  Box,
  PasskeyStep,
  Sheet,
  Step,
  Technical,
  createKept,
  useBusy,
  useHost,
  usePasskey,
  useRunning,
  useSender,
  wordsOfProblem,
} from "../../../sdk";
import type { Setting } from "../entities/contract";
import { standingOf } from "../entities/draft";
import { type Changing, type ChangingState, createChanging } from "../use-cases/changing";
import { After, Plan, stepOf } from "./Change";
import { Controls } from "./Controls";
import { Door, isDoor } from "./Door";
import styles from "./SettingSheet.module.css";
import { WORDS } from "./words";

/** What is picked and not saved outlives a reload of this tab, of one setting at a time. */
const KEPT = createKept("oracle.setting");

export interface SettingSheetProps {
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
  const { data: setting, problem } = state;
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

interface NowProps {
  readonly state: ChangingState;
  readonly setting: Setting;
  readonly changing: Changing;
  readonly onClose: () => void;
}

function Now(props: NowProps) {
  const { state, changing, onClose } = props;
  switch (stepOf(state)) {
    case "done":
      return state.change !== null && <After change={state.change} onDone={onClose} />;
    case "sign":
      return (
        <PasskeyStep state={state} onSign={() => void changing.sign()} onBack={changing.goBack}>
          <p>{WORDS.kept}</p>
        </PasskeyStep>
      );
    case "pick":
      return <Pick {...props} />;
  }
}

/** What is picked from a list, and not typed. */
const PICKED: ReadonlySet<Setting["by"]> = new Set(["choices", "several"]);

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
      <Plan state={state} onSave={() => void changing.save()} isTyped={!PICKED.has(setting.by)} />
      <Origin setting={setting} />
    </form>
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
