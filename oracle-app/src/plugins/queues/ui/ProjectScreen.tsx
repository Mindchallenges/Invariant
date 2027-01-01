"use client";

import { useEffect, useRef } from "react";
import { Act, Button, OpenProjectSheet, ProjectSheetButtons, ScreenLink, Technical, classes, tintOf, useFocusKept, useHasScreen, useHost, useQuery } from "../../../sdk";
import type { Project } from "../entities/contract";
import type { Looking, LookingState } from "../use-cases/lines";
import { AddTask } from "./AddTask";
import { Down } from "./Down";
import { Added } from "./Line";
import styles from "./Screens.module.css";
import { StopSheet } from "./StopSheet";
import { Suggested } from "./Suggested";
import { Trouble } from "./Trouble";
import { Waits } from "./Waits";
import { useKnown, useOne, useOpenAdding, useOpenSheet, useOpenStop } from "./looking";
import { WORDS } from "./words";

const SETTINGS = "settings";

/** One project, top to bottom (board 4). The address says which. */
export function ProjectScreen() {
  const query = useQuery();
  // The address is not told yet, and this would ask for a project without a name.
  if (query === null) return <p role="status">{WORDS.reading}</p>;
  const { project } = query;
  // An address that names none shows the way to all of them.
  if (project === undefined) return <Back />;
  return <OneProject key={project} project={project} query={query} />;
}

const Back = () => (
  <ScreenLink screen="" className={styles.back}>
    {WORDS.all}
  </ScreenLink>
);

function OneProject({ project, query }: { project: string; query: Readonly<Record<string, string>> }) {
  const [state, looking] = useOne(project);
  const { stop, open, close } = useOpenStop(query, state.lines);
  const { isAdding, openAdding, closeAdding } = useOpenAdding(query);
  const { sheet, openSheet, closeSheet } = useOpenSheet(query);
  const known = useKnown(state.lines, stop);
  const { data } = state;
  const box = useRef<HTMLDivElement>(null);
  useFocusKept(box);
  // However it is closed, by Back too: what was done there may show on the line.
  useEffect(() => (sheet === null ? undefined : () => void looking.wake()), [sheet, looking]);
  return (
    <div ref={box} tabIndex={-1} className={styles.one}>
      <Back />
      {data === null && state.problem === null && <p role="status">{WORDS.reading}</p>}
      <Trouble state={state} />
      {data !== null && <Whole data={data} state={state} looking={looking} onOpen={open} onAdd={openAdding} onSheet={openSheet} />}
      {stop !== null && <StopSheet key={stop} stopKey={stop} known={known} onClose={close} onStop={open} />}
      {isAdding && <AddTask project={project} onClose={closeAdding} onChanged={() => void looking.wake()} />}
      {sheet !== null && <OpenProjectSheet id={sheet} project={project} onClose={closeSheet} />}
    </div>
  );
}

interface WholeProps {
  readonly data: Project;
  readonly state: LookingState<Project>;
  readonly looking: Looking<Project>;
  readonly onOpen: (stop: string) => void;
  readonly onAdd: () => void;
  readonly onSheet: (id: string) => void;
}

function Whole({ data, state, looking, onOpen, onAdd, onSheet }: WholeProps) {
  const { asked, parts, waits, suggested, actions, technical } = data;
  const { project, name, tint, says, tone, totals, unread } = data.line;
  const line = state.lines.get(project);
  const { navigation } = useHost();
  const hasSettings = useHasScreen(SETTINGS);
  const isEmpty = data.line.past.length + data.line.now.length + data.line.next.length === 0;
  const figures = [totals, parts].filter((one) => one !== null && one !== "").join(", ");
  return (
    <>
      <div>
        <h2 className={classes(styles.name, tintOf(tint))}>{name}</h2>
        <p className={classes(styles.stands, styles[tone])}>{says}</p>
        {figures !== "" && <p className={styles.figures}>{figures}</p>}
      </div>
      {unread !== null && <p className={styles.asked}>{unread}</p>}
      <p className={styles.asked}>{asked}</p>
      <Waits cards={waits} open={state.open} onToggle={looking.toggle} onStop={onOpen} />
      <Suggested rows={suggested === null ? [] : [suggested]} onStop={onOpen} />
      <div className={styles.buttons}>
        {unread === null && (
          <Button main onClick={onAdd}>
            {WORDS.adding.title}
          </Button>
        )}
        <ProjectSheetButtons onOpen={onSheet} />
        {actions.map((action, n) => (
          // By its place: "Resume" is the button "Pause" was, and keeps its keyboard.
          <Act key={n} action={action} onStop={onOpen} />
        ))}
        {hasSettings && <Button onClick={() => navigation.go(SETTINGS, { project })}>{WORDS.settings}</Button>}
      </div>
      {line !== undefined && !isEmpty && (
        <>
          <Down state={line} onMore={(side) => looking.more(project, side)} onOpen={onOpen} />
          <Added state={line} />
        </>
      )}
      {isEmpty && unread === null && <p className={styles.figures}>{WORDS.empty}</p>}
      <Technical details={technical} />
    </>
  );
}
