import { definePlugin } from "../../sdk";
import { ConversationScreen } from "./ui/ConversationScreen";
import { LeftoversScreen } from "./ui/LeftoversScreen";
import { NewConversation } from "./ui/NewConversation";
import { TaskScreen } from "./ui/TaskScreen";
import { WORDS } from "./ui/words";

/** No tab of its own: a task is opened from its stop on a line, from a card or from a notice, and its conversation from there. What outlived its task is opened from its count under the lines, and a new conversation from a project's screen. */
export default definePlugin({
  id: "oracle-sessions",
  screens: [
    { path: "task", title: WORDS.task, tab: "", View: TaskScreen },
    { path: "conversation", title: WORDS.conversation, tab: "", View: ConversationScreen },
    { path: "leftovers", title: WORDS.leftovers.title, tab: "", View: LeftoversScreen },
  ],
  projectSheets: [{ id: "conversation", words: WORDS.opening.over, View: NewConversation }],
});
