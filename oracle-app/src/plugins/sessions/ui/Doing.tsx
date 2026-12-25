"use client";

import { Act, ActRow, useHost } from "../../../sdk";
import type { Action, Step } from "../entities/contract";
import { openingOf } from "./desk";

/** A stop another feature asks for is opened on the lines, with its sheet. */
function useOnStop(): (key: string) => void {
  const { navigation } = useHost();
  return (stop) => navigation.go("", { stop });
}

/** One thing that may be done about the task, as a button. */
export const Do = ({ action, main = false }: { action: Action; main?: boolean }) => <Act action={action} main={main} onStop={useOnStop()} />;

/** The same as a row, with what it does. */
export const DoRow = ({ step: { title, says, action } }: { step: Step }) => <ActRow title={title} says={says} action={action} onStop={useOnStop()} />;

/** The way to the agent's own conversation. */
export const Opening = ({ of, children }: { of: string; children: string }) => <Do action={openingOf(of, children)} />;
