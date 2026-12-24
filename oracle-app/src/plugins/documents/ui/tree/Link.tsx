import type { ComponentType } from "react";
import { Heard } from "../../../../sdk";
import { outside } from "../../entities/said";
import { beside } from "../../entities/where";
import { To, useOpen } from "../To";
import { WORDS } from "../words";
import { type DrawProps, Inside } from "./kinds";
import styles from "./tree.module.css";

/** To a page or a need of these documents; a place on it where the link names one. */
function Within({ shown }: DrawProps) {
  const open = useOpen();
  const { page, place, need } = shown.node.has;
  if (open === null || page === undefined) return <Nowhere shown={shown} />;
  return (
    <To to={beside(open.where, page, place ?? need ?? null)} className={styles.link}>
      <Inside shown={shown} />
    </To>
  );
}

/** Opens beside the app, and tells the other side nothing of where it was. */
function Outside({ shown }: DrawProps) {
  const address = outside(shown.node.has["address"]);
  if (address === null) return <Nowhere shown={shown} />;
  return (
    <a href={address} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer" className={styles.link}>
      <Inside shown={shown} />{" "}
      <span aria-hidden="true">↗</span>
      <Heard>({WORDS.leadsOut})</Heard>
    </a>
  );
}

const Nowhere = ({ shown }: DrawProps) => (
  <span className={styles.nowhere} title={WORDS.leadsNowhere}>
    <Inside shown={shown} />{" "}
    <Heard>({WORDS.leadsNowhere})</Heard>
  </span>
);

/** By what the engine says a link leads to (documents/tree.py, `LEADS`). */
const LEADS: Readonly<Record<string, ComponentType<DrawProps>>> = {
  page: Within,
  need: Within,
  outside: Outside,
  nowhere: Nowhere,
};

export function Link({ shown }: DrawProps) {
  const leads = shown.node.has["leads"] ?? "";
  const Leads = Object.hasOwn(LEADS, leads) ? (LEADS[leads] ?? Nowhere) : Nowhere;
  return <Leads shown={shown} />;
}
