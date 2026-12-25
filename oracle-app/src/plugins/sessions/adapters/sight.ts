import type { Sight } from "../use-cases/presence";

const isSeen = () => document.visibilityState !== "hidden";

/** Whether the page is in view, as the browser says it. */
export const browserSight: Sight = {
  isSeen,
  watch(changed) {
    const look = () => changed(isSeen());
    document.addEventListener("visibilitychange", look);
    window.addEventListener("pageshow", look);
    return () => {
      document.removeEventListener("visibilitychange", look);
      window.removeEventListener("pageshow", look);
    };
  },
};
