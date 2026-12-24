import type { Detail } from "../entities/contract";
import styles from "./parts.module.css";

/** Names with their values as a table, on a sheet and on the screen. */
export function Facts({ facts, name }: { facts: readonly Detail[]; name: string }) {
  if (facts.length === 0) return null;
  return (
    <table className={styles.facts} aria-label={name}>
      <tbody>
        {facts.map(({ name: what, value }) => (
          <tr key={what}>
            <th scope="row">{what}</th>
            <td>{value}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
