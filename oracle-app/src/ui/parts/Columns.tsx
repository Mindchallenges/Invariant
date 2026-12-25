import type { ReactNode } from "react";
import styles from "./Columns.module.css";

/** Two columns beside each other on a Mac, one under the other on a phone. */
export const Columns = ({ children }: { children: ReactNode }) => <div className={styles.columns}>{children}</div>;

export const Column = ({ children }: { children: ReactNode }) => <div className={styles.column}>{children}</div>;
