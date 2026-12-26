"use client";

import { type ComponentType, useEffect, useState } from "react";
import { useHere, useHost, usePoll, useQuery, useRunning, wordsOfProblem } from "../../../sdk";
import type { Settings } from "../entities/contract";
import { createListing } from "../use-cases/listing";
import { AlertsSheet } from "./AlertsSheet";
import { Group } from "./Group";
import { Lock } from "./Lock";
import { Projects } from "./Projects";
import { SettingSheet, type SettingSheetProps } from "./SettingSheet";
import styles from "./SettingsScreen.module.css";
import { useOver } from "./over";
import { WORDS } from "./words";

/** The rows that stand on no setting and have a sheet of their own, by their key. */
const SHEETS: ReadonlyMap<string, ComponentType<SettingSheetProps>> = new Map([["door.alerts", AlertsSheet]]);

/** Every setting of one project (board 5). The address says which, and which one is open. */
export function SettingsScreen() {
  const query = useQuery();
  // An exported page knows no address yet, and would read the wrong project first.
  return query === null ? <p role="status">{WORDS.opening}</p> : <Board query={query} />;
}

function Board({ query }: { query: Readonly<Record<string, string>> }) {
  const { reader, clock } = useHost();
  const here = useHere();
  const [wanted, open] = [query["project"] ?? null, query["key"] ?? null];
  const [listing] = useState(() => createListing(reader, clock, wanted));
  useRunning(listing);
  useEffect(() => listing.show(wanted), [listing, wanted]);
  const { data, problem } = usePoll(listing);
  const project = wanted ?? data?.project ?? null;
  const over = useOver(project === null ? {} : { project });

  if (data === null) return <p role="status">{problem === null ? WORDS.opening : wordsOfProblem(problem)}</p>;
  const OpenSheet = SHEETS.get(open ?? "") ?? SettingSheet;
  return (
    <div className={styles.board}>
      <p className={styles.asked}>{data.asked}</p>
      <Projects projects={data.projects} picked={project} onPick={(key) => here.replace({ project: key })} />
      <p className={styles.lock}>
        <Lock says={null} />
        <span>{data.lock}</span>
      </p>
      <Groups
        data={data.project === project ? data : null}
        onOpen={(key) => {
          if (project !== null) over.open({ key });
        }}
      />
      {open !== null && project !== null && (
        <OpenSheet
          key={`${project} ${open}`}
          project={project}
          settingKey={open}
          onClose={over.close}
          onChanged={() => void listing.wake()}
        />
      )}
    </div>
  );
}

/** @param data null while another project's are still on their way */
function Groups({ data, onOpen }: { data: Settings | null; onOpen: (key: string) => void }) {
  if (data === null) return <p role="status">{WORDS.opening}</p>;
  if (data.unread !== null) return <p role="status">{data.unread}</p>;
  return (
    <div className={styles.groups}>
      {data.groups.map((group) => (
        <Group key={group.id} group={group} onOpen={onOpen} />
      ))}
    </div>
  );
}
