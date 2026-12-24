import { definePlugin } from "../../sdk";
import { ProjectScreen } from "./ui/ProjectScreen";
import { QueuesScreen } from "./ui/QueuesScreen";
import { WORDS } from "./ui/words";

/** Every project as a line, one project down the page, and a stop's sheet over both. */
export default definePlugin({
  id: "oracle-queues",
  tabs: [{ title: WORDS.tab, screen: "" }],
  screens: [
    { path: "", title: WORDS.tab, View: QueuesScreen },
    { path: "project", title: WORDS.title, tab: "", View: ProjectScreen },
  ],
});
