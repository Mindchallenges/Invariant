/**
 * The app's SDK: all a plug-in's `ui/` and its entry may import of the host.
 *
 * The inner layers of a plug-in have doors of their own (`./entities`,
 * `./use-cases`, `./adapters`): this one reaches the components, which they must
 * not. What each thing is for stands in the app's README.
 */
export const SDK_VERSION = "0.11.0";

export * from "./plugin";
export * from "./adapters";
export {
  type HostPorts,
  type Runs,
  useActions,
  useActionState,
  useBusy,
  useHasScreen,
  useHere,
  useHost,
  useNow,
  usePasskey,
  usePoll,
  usePolled,
  useQuery,
  useRunning,
  useSender,
} from "../ui/host";
export { useAfterAction, useFocusHeld, useFocusKept } from "../ui/after";
export { TODAY } from "../ui/base-path";
export { classes } from "../ui/css";
export { useRoomBeside } from "../ui/room";
export { tintOf } from "../ui/tints";
export { wordsOfLeft, wordsOfNotSigned, wordsOfProblem } from "../ui/words";
export { Act, ActRow, todayAt } from "../ui/parts/Act";
export { Age } from "../ui/parts/Age";
export { Ago } from "../ui/parts/Ago";
export { Back } from "../ui/parts/Back";
export { Box } from "../ui/parts/Box";
export { Button, LinkButton } from "../ui/parts/Button";
export { Card } from "../ui/parts/Card";
export { Choice, Choices } from "../ui/parts/Choice";
export { Column, Columns } from "../ui/parts/Columns";
export { DocumentBlocks } from "../ui/parts/DocumentBlocks";
export { DrawingFrame } from "../ui/parts/DrawingFrame";
export { Exact } from "../ui/parts/Exact";
export { Field } from "../ui/parts/Field";
export { Follows } from "../ui/parts/Follows";
export { FullScreen } from "../ui/parts/FullScreen";
export { Heard } from "../ui/parts/Heard";
export { Line } from "../ui/parts/Line";
export { Mark } from "../ui/parts/Mark";
export { Part } from "../ui/parts/Part";
export { PasskeyStep } from "../ui/parts/PasskeyStep";
export { OpenProjectSheet, ProjectSheetButtons } from "../ui/parts/ProjectSheets";
export { Row } from "../ui/parts/Row";
export { ScreenFrame, ScreenHead } from "../ui/parts/ScreenFrame";
export { ScreenLink } from "../ui/parts/ScreenLink";
export { Select } from "../ui/parts/Select";
export { Sheet } from "../ui/parts/Sheet";
export { Step } from "../ui/parts/Step";
export { TapRow } from "../ui/parts/TapRow";
export { Technical } from "../ui/parts/Technical";
export { Warning } from "../ui/parts/Warning";
export { Ways } from "../ui/parts/Ways";
export { useDialog } from "../ui/parts/dialog";
