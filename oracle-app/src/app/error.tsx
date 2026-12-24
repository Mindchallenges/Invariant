"use client";

import { Button } from "../ui/parts/Button";
import { Card } from "../ui/parts/Card";
import { WORDS } from "../ui/words";

/** A screen that broke, inside the frame: the header and the other tabs still work. */
export default function Broken({ reset }: { reset: () => void }) {
  return (
    <Card title={WORDS.brokenTitle}>
      <p>{WORDS.broken}</p>
      <Button main onClick={reset}>
        {WORDS.loadAgain}
      </Button>
    </Card>
  );
}
