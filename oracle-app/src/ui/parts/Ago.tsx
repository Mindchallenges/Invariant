"use client";

import { agoOf } from "../../entities/ago";
import { useHost, useNow } from "../host";
import { wordsOfAgo } from "../words";

const MINUTE = 60_000;

/** How long ago something was, kept true while it is on the screen.
 * `since` is in seconds since 1970, as the engine says every time. */
export function Ago({ since }: { since: number }) {
  const now = useNow(useHost().clock, MINUTE);
  // Before there is a clock, on the exported page, nothing is said.
  return (
    <time dateTime={new Date(since * 1000).toISOString()}>
      {now === 0 ? "" : wordsOfAgo(agoOf(since, now))}
    </time>
  );
}
