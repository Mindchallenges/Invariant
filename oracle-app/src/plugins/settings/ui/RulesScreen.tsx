"use client";

import { useState } from "react";
import { useHere, useHost, useQuery, useRoomBeside } from "../../../sdk";
import { createHouse } from "../use-cases/house";
import { RuleScreen } from "./RuleScreen";
import styles from "./Rules.module.css";
import { type OpenRule, RulesList } from "./RulesList";
import { WORDS } from "./words";

/**
 * The house rules of a project, and one of them. The address says which: a phone
 * shows the list or the rule, a Mac the rule beside the list. An address that names
 * no rule shows the list, whichever of the two screens it is.
 */
export function RulesScreen() {
  const query = useQuery();
  return query === null ? <p role="status">{WORDS.opening}</p> : <Rulebooks query={query} />;
}

function Rulebooks({ query }: { query: Readonly<Record<string, string>> }) {
  const { reader, clock, navigation } = useHost();
  const here = useHere();
  const hasRoom = useRoomBeside();
  const { project = null, id = null, act = null } = query;
  const [house] = useState(() => createHouse(reader, clock, project));
  const isOne = project !== null && id !== null;
  const open: OpenRule = (of, rule) => {
    if (hasRoom) here.push({ project: of, id: rule });
    else navigation.go("rule", { project: of, id: rule });
  };
  return (
    <div className={styles.whole}>
      {(hasRoom || !isOne) && (
        <div className={hasRoom ? styles.beside : styles.alone}>
          <RulesList house={house} wanted={project} open={id} isAdding={act === "add" && !isOne} onOpen={open} />
        </div>
      )}
      {isOne && (
        <div className={styles.alone}>
          <RuleScreen key={`${project} ${id}`} project={project} id={id} act={act} isBeside={hasRoom} onChanged={() => void house.wake()} />
        </div>
      )}
    </div>
  );
}
