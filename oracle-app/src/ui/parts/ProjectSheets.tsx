"use client";

import { useInstalled } from "../host";
import { Button } from "./Button";

/** The buttons of what other features open on a project's screen, in their order. */
export function ProjectSheetButtons({ onOpen }: { onOpen: (id: string) => void }) {
  return useInstalled().projectSheets.map(({ id, words }) => (
    <Button key={id} onClick={() => onOpen(id)}>
      {words}
    </Button>
  ));
}

/** One of them, over the screen of `project`; nothing where no feature of this app has it. */
export function OpenProjectSheet({ id, project, onClose }: { id: string; project: string; onClose: () => void }) {
  const sheet = useInstalled().projectSheets.find((one) => one.id === id);
  return sheet === undefined ? null : <sheet.View project={project} onClose={onClose} />;
}
