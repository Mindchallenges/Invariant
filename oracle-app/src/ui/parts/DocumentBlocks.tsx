"use client";

import { useInstalled } from "../host";

/** What other features put beside a document: each in its own place, in their order. */
export function DocumentBlocks({ project, page }: { project: string; page: string }) {
  return useInstalled().documentBlocks.map(({ id, View }) => <View key={id} project={project} page={page} />);
}
