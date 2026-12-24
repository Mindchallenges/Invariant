import type { Cancel, Page } from "../use-cases/ports";
import { createKept } from "./kept";

const loadedFor = createKept("oracle.loadedFor");

/** Where letters go. A ring, a box and a button have the keyboard too, and nothing is typed there. */
const FIELDS =
  "textarea, select, [contenteditable], " +
  "input:not([type=radio], [type=checkbox], [type=button], [type=submit], [type=file])";

export const browserPage: Page = {
  typing: () => document.activeElement?.matches(FIELDS) ?? false,
  loadedFor: loadedFor.read,
  rememberLoadedFor: loadedFor.write,
  loadAgain: () => location.reload(),
};

/** Calls back when somebody looks at the page again, or the network is back. */
export function onReturn(back: () => void): Cancel {
  const shown = () => {
    if (document.visibilityState === "visible") back();
  };
  document.addEventListener("visibilitychange", shown);
  window.addEventListener("online", back);
  window.addEventListener("pageshow", back);
  return () => {
    document.removeEventListener("visibilitychange", shown);
    window.removeEventListener("online", back);
    window.removeEventListener("pageshow", back);
  };
}
