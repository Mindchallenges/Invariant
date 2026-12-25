import type { Command } from "./contract";

/** The commands that begin like what is typed; null where none is being typed, or one is whole already. */
export function matching(draft: string, commands: readonly Command[]): readonly Command[] | null {
  if (!/^\/\S*$/.test(draft) || commands.some(({ command }) => command === draft)) return null;
  return commands.filter(({ command }) => command.startsWith(draft));
}
