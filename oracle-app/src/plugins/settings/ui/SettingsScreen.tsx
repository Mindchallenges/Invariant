"use client";

import { useEffect, useRef, useState } from "react";
import { classes, tintOf, useHere, useHost, usePoll, useQuery, useRunning, wordsOfProblem } from "../../../sdk";
import type { Settings } from "../entities/contract";
import { createListing } from "../use-cases/listing";
import { Group } from "./Group";
import { Lock } from "./Lock";
import { SettingSheet } from "./SettingSheet";
import styles from "./SettingsScreen.module.css";
import { WORDS } from "./words";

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
  /** Whether the open sheet was opened from here, so that closing it is going back. */
  const pushed = useRef(false);
  const project = wanted ?? data?.project ?? null;

  if (data === null) return <p role="status">{problem === null ? WORDS.opening : wordsOfProblem(problem)}</p>;
  const close = () => {
    if (pushed.current) here.back();
    else here.replace(project === null ? {} : { project });
    pushed.current = false;
  };
  return (
    <div className={styles.board}>
      <p className={styles.asked}>{data.asked}</p>
      <Projects data={data} picked={project} />
      <p className={styles.lock}>
        <Lock says={null} />
        <span>{data.lock}</span>
      </p>
      <Groups
        data={data.project === project ? data : null}
        onOpen={(key) => {
          if (project === null) return;
          here.push({ project, key });
          pushed.current = true;
        }}
      />
      {open !== null && project !== null && (
        <SettingSheet
          key={`${project} ${open}`}
          project={project}
          settingKey={open}
          onClose={close}
          onChanged={() => void listing.wake()}
        />
      )}
    </div>
  );
}

function Projects({ data, picked }: { data: Settings; picked: string | null }) {
  const here = useHere();
  return (
    <div role="group" aria-label={WORDS.projects} className={styles.projects}>
      {data.projects.map(({ key, name, tint, unread }) => (
        <button
          key={key}
          type="button"
          className={classes(styles.project, tintOf(tint))}
          aria-pressed={key === picked}
          onClick={() => here.replace({ project: key })}
        >
          <span>{unread === null ? name : `${name}, ${WORDS.unread}`}</span>
        </button>
      ))}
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
