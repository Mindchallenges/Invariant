import { addressOf } from "../../../sdk/entities";
import { type Answered, type Question, getQuestionsIdFilesFile } from "./contract";

/** The titles of the choices an answer names, in the question's order. */
export const titlesOf = ({ choices }: Question, answer: Pick<Answered, "choices">): readonly string[] =>
  choices.filter((choice) => answer.choices.includes(choice.number)).map((choice) => choice.title);

/** Where a file of a question is. Its name comes from what is in it. */
export const addressOfFile = (id: string, file: string): string =>
  addressOf(getQuestionsIdFilesFile, { id, file });
