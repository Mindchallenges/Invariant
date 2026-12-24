import { LinkButton } from "../ui/parts/Button";
import { Card } from "../ui/parts/Card";
import { WORDS } from "../ui/words";
import { BASE_PATH } from "../ui/base-path";

/** In place of Next.js's own, which carries styles in its markup (ADR-045 D1). */
export default function NotFound() {
  return (
    <Card title={WORDS.notFoundTitle}>
      <p>{WORDS.notFound}</p>
      <LinkButton main href={`${BASE_PATH}/`}>
        {WORDS.toFront}
      </LinkButton>
    </Card>
  );
}
