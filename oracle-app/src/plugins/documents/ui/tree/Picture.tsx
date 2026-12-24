import { type Route, addressOf } from "../../../../sdk";
import { getDocumentsPicture } from "../../entities/contract";
import { useOpen } from "../To";
import { WORDS } from "../words";
import type { DrawProps } from "./kinds";
import styles from "./tree.module.css";

/** The address of a picture in the documents that are open. */
export function usePicture(): (name: string) => string {
  const open = useOpen();
  return (name) => {
    const draft = open?.where.draft;
    const query = { project: open?.where.project ?? "", name, ...(draft ? { draft } : {}) };
    return addressOf(getDocumentsPicture as Route<unknown, unknown>, {}, query);
  };
}

/** A picture, or what it shows in words where it cannot be shown. */
export function Picture({ shown: { node } }: DrawProps) {
  const address = usePicture();
  const { image } = node.has;
  if (image === undefined) return <span className={styles.why}>{node.text || WORDS.noPicture}</span>;
  return <img className={styles.picture} src={address(image)} alt={node.text || WORDS.picture} loading="lazy" decoding="async" />;
}
