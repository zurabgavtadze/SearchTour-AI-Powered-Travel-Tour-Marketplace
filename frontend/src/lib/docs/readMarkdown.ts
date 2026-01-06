import fs from "node:fs/promises";
import path from "node:path";

export async function readMarkdown(relPathFromDocs: string): Promise<string> {
  const fullPath = path.join(process.cwd(), "content", "docs", relPathFromDocs);
  return fs.readFile(fullPath, "utf-8");
}
