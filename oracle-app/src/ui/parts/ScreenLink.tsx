"use client";

import Link from "next/link";
import type { MouseEvent, ReactNode } from "react";
import { hrefOf } from "../../entities/screens";

interface ScreenLinkProps {
  /** The screen's path, which is its name. */
  readonly screen: string;
  readonly query?: Readonly<Record<string, string>>;
  readonly className?: string | undefined;
  /** It leads to what is open. */
  readonly current?: boolean;
  /** A plain tap, before it leads anywhere. `preventDefault` keeps the reader here. */
  readonly onTap?: (event: MouseEvent) => void;
  readonly children: ReactNode;
}

const isPlain = (event: MouseEvent) =>
  event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey;

/** A link to a screen of the app, a real one: it can be copied and opened beside. */
export function ScreenLink({ screen, query = {}, className, current = false, onTap, children }: ScreenLinkProps) {
  return (
    <Link
      href={hrefOf(screen, query)}
      // Its page is a file of this Mac's, and there may be hundreds of links to it.
      prefetch={false}
      className={className}
      aria-current={current ? "page" : undefined}
      onClick={(event) => {
        if (isPlain(event)) onTap?.(event);
      }}
    >
      {children}
    </Link>
  );
}
