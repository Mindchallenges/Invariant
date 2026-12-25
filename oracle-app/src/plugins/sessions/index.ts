import { definePlugin } from "../../sdk";
import { ConversationScreen } from "./ui/ConversationScreen";
import { TaskScreen } from "./ui/TaskScreen";
import { WORDS } from "./ui/words";

/** No tab of its own: a task is opened from its stop on a line, from a card or from a notice, and its conversation from there. */
export default definePlugin({
  id: "oracle-sessions",
  screens: [
    { path: "task", title: WORDS.task, tab: "", View: TaskScreen },
    { path: "conversation", title: WORDS.conversation, tab: "", View: ConversationScreen },
  ],
});
