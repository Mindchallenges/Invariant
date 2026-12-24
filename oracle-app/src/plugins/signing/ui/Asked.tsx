import { Ago, Follows, Row, tintOf } from "../../../sdk";
import type { Detail, Signoff } from "../entities/contract";
import styles from "./Asked.module.css";
import { Facts } from "./Facts";
import { Part } from "./Part";
import parts from "./parts.module.css";
import { WORDS } from "./words";

/** What is asked, in the order of the board. What cannot be undone is seen with nothing opened. */
export function Asked({ request }: { request: Signoff }) {
  const { does, follows, recorded, more, who, reason, signs, lines } = request;
  return (
    <>
      <Head request={request} />
      <Part title={WORDS.does}>
        <p>{does}</p>
        {follows !== null && <Follows follows={follows} />}
        {recorded !== null && <p>{recorded}</p>}
        <More more={more} />
      </Part>
      <Part title={WORDS.who}>
        <p>{who}</p>
        {reason !== null && <blockquote className={parts.quoted}>{reason}</blockquote>}
      </Part>
      <Part title={WORDS.signs}>
        {signs.length === 0 ? (
          <Exact lines={lines} />
        ) : (
          <>
            <Facts facts={signs} name={WORDS.signs} />
            <Row title={WORDS.exact}>
              <Exact lines={lines} />
            </Row>
          </>
        )}
      </Part>
    </>
  );
}

function Head({ request: { name, tint, since, title, says } }: { request: Signoff }) {
  return (
    <header className={styles.head}>
      <p className={parts.dim}>
        <strong className={tint === null ? styles.who : tintOf(tint)}>{name ?? WORDS.thisMac}</strong> {WORDS.asks}{" "}
        <Ago since={since} />
      </p>
      <h2 className={parts.title}>{title}</h2>
      <p>{says}</p>
    </header>
  );
}

function More({ more }: { more: readonly Detail[] }) {
  if (more.length === 0) return null;
  return (
    <Row title={WORDS.more} under={WORDS.moreUnder}>
      <dl className={styles.more}>
        {more.map(({ name, value }) => (
          <div key={name}>
            <dt className={styles.name}>{name}</dt>
            <dd className={styles.value}>{value}</dd>
          </div>
        ))}
      </dl>
    </Row>
  );
}

/** The plan's own lines, whole and as they are signed. */
function Exact({ lines }: { lines: readonly string[] }) {
  return (
    <div className={styles.exact}>
      {lines.map((line, at) => (
        <code key={`${at} ${line}`} className={styles.line}>
          {line}
        </code>
      ))}
    </div>
  );
}
