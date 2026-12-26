"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import {
  Back,
  Button,
  Card,
  PasskeyStep,
  ScreenHead,
  Step,
  Technical,
  createKept,
  tintOf,
  useBusy,
  useHasScreen,
  useHost,
  usePasskey,
  useQuery,
  useRunning,
  useSender,
  wordsOfProblem,
} from "../../../sdk";
import type { TaskModel } from "../entities/contract";
import { hasNow } from "../entities/picked";
import { type Choosing, type ChoosingState, createChoosing } from "../use-cases/choosing";
import { After, Plan, stepOf } from "./Change";
import styles from "./TaskModelScreen.module.css";
import { WORDS, wordsOfWhy } from "./words";
import { WorkList } from "./WorkList";

/** The screen of the lines that has the task's own; another feature brings it. */
const LINE = "project";

/** What is picked and not saved outlives a reload of this tab, of one task at a time. */
const KEPT = createKept("oracle.task-model");

/** What a waiting task works with (ADR-045 ruling 43). The address says which. */
export function TaskModelScreen() {
  const query = useQuery();
  if (query === null) return <p role="status">{WORDS.opening}</p>;
  const { stop } = query;
  // Another task is another choice: nothing picked for one is ever sent for the other.
  return stop === undefined ? <NoTask /> : <OneTask key={stop} stop={stop} />;
}

/** The address names none. Every waiting task stands on a line, so it leads there. */
function NoTask() {
  const { navigation } = useHost();
  useEffect(() => navigation.instead(""), [navigation]);
  return <p role="status">{WORDS.task.toLines}</p>;
}

function useChoosing(stop: string): readonly [Choosing, ChoosingState] {
  const { reader, clock, busy } = useHost();
  const [sender, passkey] = [useSender(), usePasskey()];
  const [choosing] = useState(() => createChoosing({ stop, reader, sender, clock, passkey, busy, kept: KEPT }));
  useRunning(choosing);
  // Whoever goes back to the line wants none of it. A passkey still asked for would hold up the next change.
  useEffect(() => choosing.leave, [choosing]);
  const state = useSyncExternalStore(choosing.watch, choosing.state, choosing.state);
  useBusy(state.draft !== null || state.run !== null);
  return [choosing, state];
}

function OneTask({ stop }: { stop: string }) {
  const [choosing, state] = useChoosing(stop);
  const { navigation } = useHost();
  const { data, problem } = state;
  if (data === null) {
    return (
      <Card title={WORDS.task.title}>
        <p role="status">{problem === null ? WORDS.opening : wordsOfProblem(problem)}</p>
        {problem?.kind === "refused" && <Button onClick={() => navigation.go("")}>{WORDS.task.lines}</Button>}
      </Card>
    );
  }
  return (
    <article className={styles.screen}>
      <div className={tintOf(data.tint)}>
        <Back screen={LINE} query={{ project: data.project }}>
          <span aria-hidden="true">‹&nbsp;</span>
          {data.name}
        </Back>
      </div>
      <ScreenHead title={data.title}>
        <Joined task={data} />
        <p role="status" className={styles.dim}>
          {closedBy(data, state) ?? data.says}
        </p>
      </ScreenHead>
      <Step name={stepOf(state)}>
        <Now task={data} state={state} choosing={choosing} />
      </Step>
      <Technical details={data.technical} />
    </article>
  );
}

/** "“One”, “Two” and “Three”". */
const TITLES = new Intl.ListFormat("en-GB");

/** Every task that is done with it as one, by its whole title. What is picked and signed here is for each of them. */
function Joined({ task: { more, joined } }: { task: TaskModel }) {
  if (more === null) return null;
  return <p className={styles.joined}>{`${more} ${TITLES.format(joined.map((title) => `“${title}”`))}.`}</p>;
}

interface NowProps {
  readonly task: TaskModel;
  readonly state: ChoosingState;
  readonly choosing: Choosing;
}

function Now({ task, state, choosing }: NowProps) {
  const { navigation } = useHost();
  const hasLine = useHasScreen(LINE);
  switch (stepOf(state)) {
    case "done":
      return (
        state.change !== null && (
          <After change={state.change} onDone={() => navigation.go(hasLine ? LINE : "settings", { project: task.project })} />
        )
      );
    case "sign":
      return (
        <PasskeyStep state={state} onSign={() => void choosing.sign()} onBack={choosing.goBack}>
          <p>{WORDS.task.kept(task.joined.length === 0)}</p>
        </PasskeyStep>
      );
    case "pick":
      return <Pick task={task} state={state} choosing={choosing} />;
  }
}

/** Why nothing can be picked: it is under way, no line has it any more, or it cannot be read now. */
function closedBy({ fixed }: TaskModel, { problem }: ChoosingState): string | null {
  return problem?.kind === "refused" ? problem.says : fixed;
}

function Pick({ task, state, choosing }: NowProps) {
  const closed = closedBy(task, state);
  if (closed !== null) {
    // The head says why, in the place of what the lists are for. Here is only what it does not say.
    const why = state.why === null ? closed : wordsOfWhy(state.why);
    return why !== closed && <p role="status">{why}</p>;
  }
  const { model, effort } = state.draft ?? hasNow(task);
  return (
    <form
      className={styles.pick}
      onSubmit={(event) => {
        event.preventDefault();
        // Return saves what is free. What is signed gets a tap of its own.
        if (state.plan?.locked === false) void choosing.save();
      }}
    >
      <WorkList title={WORDS.task.model} choices={task.models} picked={model} onPick={(value) => choosing.pick({ model: value })} />
      <WorkList title={WORDS.task.effort} choices={task.efforts} picked={effort} onPick={(value) => choosing.pick({ effort: value })} />
      <Plan state={state} onSave={() => void choosing.save()} hasLock />
    </form>
  );
}
