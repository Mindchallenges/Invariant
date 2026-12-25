import type { ReactNode, Ref } from "react";
import { Back } from "./Back";
import styles from "./ScreenFrame.module.css";

interface ScreenFrameProps {
  /** The screen it is opened from, and what the way back to it is called. */
  readonly back: { readonly screen: string; readonly words: string };
  /** The screen itself, for who gives it the keyboard. */
  readonly ref?: Ref<HTMLElement>;
  readonly children: ReactNode;
}

/** A screen that is opened from another one: the way back above all it has. Each begins at the same height. */
export function ScreenFrame({ back, ref, children }: ScreenFrameProps) {
  return (
    <article ref={ref} tabIndex={-1} className={styles.frame}>
      <Back screen={back.screen}>{back.words}</Back>
      {children}
    </article>
  );
}

interface ScreenHeadProps {
  /** The small line above the title: whose it is. */
  readonly over?: ReactNode;
  readonly title: string;
  /** The first lines: whether anything is asked, and what can be done about it at once. */
  readonly children?: ReactNode;
}

export function ScreenHead({ over, title, children }: ScreenHeadProps) {
  return (
    <header className={styles.head}>
      {over !== undefined && <p className={styles.over}>{over}</p>}
      <h2 className={styles.title}>{title}</h2>
      {children}
    </header>
  );
}
