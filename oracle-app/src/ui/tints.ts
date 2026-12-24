import styles from "./tints.module.css";

const COLOURS = [styles.first, styles.second, styles.third, styles.fourth, styles.fifth];

/** The class of a project's own colour; the sixth project has the first one's again. */
export const tintOf = (tint: number): string | undefined => COLOURS[tint % COLOURS.length];
