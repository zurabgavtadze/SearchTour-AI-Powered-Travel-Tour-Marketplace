import { readMarkdown } from "./readMarkdown";
import { parseMdCard, MdCard } from "./parseMdCard";

export async function loadMdCard(relPathFromDocs: string): Promise<MdCard> {
  const raw = await readMarkdown(relPathFromDocs);
  return parseMdCard(raw);
}
