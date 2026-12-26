"use client";

import { useState } from "react";
import { Ago, Column, Columns, Part, Row, ScreenFrame, ScreenHead, ScreenLink, Technical, tintOf, useHost, usePoll, useRunning } from "../../../sdk";
import type { ClearDays, Inspections, LandingRow, WorthALook } from "../entities/contract";
import { createInspections } from "../use-cases/inspecting";
import { Folded } from "./Folded";
import styles from "./Inspections.module.css";
import { WORDS, wordsOfRead } from "./words";

/** What the agents found on work that has landed: what stands out by name, and the rest counted (board 24). */
export function InspectionsScreen() {
  const { reader, clock } = useHost();
  const [reading] = useState(() => createInspections(reader, clock));
  useRunning(reading);
  const state = usePoll(reading);
  const says = wordsOfRead(state);
  return (
    <ScreenFrame back={{ screen: "", words: WORDS.allLines }}>
      <ScreenHead title={WORDS.title}>
        {says !== null && <p role="status">{says}</p>}
        {state.data !== null && <p>{state.data.says}</p>}
      </ScreenHead>
      {state.data !== null && (
        <div className={styles.found}>
          <Found found={state.data} />
        </div>
      )}
    </ScreenFrame>
  );
}

function Found({ found: { worth, shown, more, clear, notes, kept, technical } }: { found: Inspections }) {
  const count = clear.reduce((sum, { landings }) => sum + landings.length, 0);
  return (
    <Columns>
      {worth.length > 0 && (
        <Column>
          <Part title={WORDS.worth(worth.length)}>
            <Folded shown={shown} more={more} rows={worth.map((one) => ({ key: one.landing, row: <Card one={one} /> }))} />
          </Part>
        </Column>
      )}
      <Column>
        {clear.length > 0 && (
          <Part title={WORDS.clear(count)}>
            <ul className={styles.rows}>
              {clear.map((days) => (
                <li key={days.title}>
                  <Days days={days} />
                </li>
              ))}
            </ul>
          </Part>
        )}
        <div className={styles.notes}>
          {notes.map((note) => (
            <p key={note}>{note}</p>
          ))}
          {kept !== null && <p>{kept}</p>}
        </div>
        <Technical details={technical} />
      </Column>
    </Columns>
  );
}

/** A landing that stands out. The whole card leads to it. */
const Card = ({ one }: { one: WorthALook }) => (
  <div className={styles.card}>
    <p className={styles.over}>
      <strong className={tintOf(one.tint)}>{one.name}</strong>, <Ago since={one.at} />
    </p>
    <To one={one} />
    <p className={styles.pill}>{one.why}</p>
    <p className={styles.dim}>{one.more}</p>
  </div>
);

const Days = ({ days: { title, says, landings } }: { days: ClearDays }) => (
  <Row title={title} under={says}>
    <ul className={styles.rows}>
      {landings.map((one) => (
        <li key={one.landing} className={styles.row}>
          <div className={styles.card}>
            <To one={one} />
            <p className={styles.dim}>
              <span className={tintOf(one.tint)}>{one.name}</span>, <Ago since={one.at} />
            </p>
            <p className={styles.dim}>{one.says}</p>
          </div>
        </li>
      ))}
    </ul>
  </Row>
);

const To = ({ one: { landing, title } }: { one: WorthALook | LandingRow }) => (
  <ScreenLink screen="landing" query={{ id: landing }} className={styles.to}>
    {title}
  </ScreenLink>
);
