import { classes, tintOf } from "../../../sdk";
import type { SettingsProject } from "../entities/contract";
import styles from "./Projects.module.css";
import { WORDS } from "./words";

interface ProjectsProps {
  readonly projects: readonly SettingsProject[];
  readonly picked: string | null;
  readonly onPick: (key: string) => void;
}

/** A button for each project, in its colour. One that cannot be read says so. */
export function Projects({ projects, picked, onPick }: ProjectsProps) {
  return (
    <div role="group" aria-label={WORDS.projects} className={styles.projects}>
      {projects.map(({ key, name, tint, unread }) => (
        <button
          key={key}
          type="button"
          className={classes(styles.project, tintOf(tint))}
          aria-pressed={key === picked}
          onClick={() => onPick(key)}
        >
          <span>{unread === null ? name : `${name}, ${WORDS.unread}`}</span>
        </button>
      ))}
    </div>
  );
}
