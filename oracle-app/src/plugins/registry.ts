// The features this app is built with, in the order of their tabs. The one file
// that imports a plug-in's entry. Written by scripts/registry.mjs, which also
// writes it with a plug-in left out.
import type { Plugin } from "../sdk";
import documents from "./documents";
import questions from "./questions";
import queues from "./queues";
import reviews from "./reviews";
import sessions from "./sessions";
import settings from "./settings";
import signing from "./signing";

export const registry: Readonly<Record<string, Plugin>> = {
  "oracle-queues": queues,
  "oracle-documents": documents,
  "oracle-settings": settings,
  "oracle-questions": questions,
  "oracle-signing": signing,
  "oracle-sessions": sessions,
  "oracle-reviews": reviews,
};
