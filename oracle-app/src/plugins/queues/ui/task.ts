"use client";

import { useMemo } from "react";
import { useHasScreen, useHost } from "../../../sdk";

/** The screen of one task, another feature's. */
const TASK = "task";

/** Opens a task's own screen by its stop's key; null where the app was built without it. */
export function useOpenTask(): ((key: string) => void) | null {
  const { navigation } = useHost();
  const hasScreen = useHasScreen(TASK);
  return useMemo(() => (hasScreen ? (key) => navigation.go(TASK, { key }) : null), [navigation, hasScreen]);
}
