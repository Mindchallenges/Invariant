"use client";

import "../ui/generated/tokens.css";
import "../ui/base.css";
import Broken from "./error";

/** The frame itself broke. It replaces the whole page, so it brings its own. */
export default function BrokenFrame({ reset }: { reset: () => void }) {
  return (
    <html lang="en">
      <body>
        <main>
          <Broken reset={reset} />
        </main>
      </body>
    </html>
  );
}
