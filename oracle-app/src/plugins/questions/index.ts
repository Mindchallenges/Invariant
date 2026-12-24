import { definePlugin } from "../../sdk";
import { QuestionScreen } from "./ui/QuestionScreen";
import { WORDS } from "./ui/words";

/** No tab of its own: a question is opened from its card, its stop or its notice, all on the lines. */
export default definePlugin({
  id: "oracle-questions",
  screens: [{ path: "question", title: WORDS.title, tab: "", View: QuestionScreen }],
});
