export type MdCard = {
  title: string;
  subtitle?: string;
  body?: string;
  raw: string;
};


const stripHeading = (line: string) => line.replace(/^#{1,6}\s+/, "").trim();

export function parseMdCard(raw: string): MdCard {
  const text = raw.replace(/\r\n/g, "\n").trim();
  const lines = text.split("\n");

  // Title: first H1
  const h1Index = lines.findIndex((l) => /^#\s+/.test(l));
  const title = h1Index >= 0 ? stripHeading(lines[h1Index]) : "";

  // Subtitle: first H2 after H1 (optional)
  let subtitle: string | undefined;
  let startBodyFrom = h1Index >= 0 ? h1Index + 1 : 0;

  const h2Index = lines.slice(startBodyFrom).findIndex((l) => /^##\s+/.test(l));
  if (h2Index >= 0) {
    const abs = startBodyFrom + h2Index;
    subtitle = stripHeading(lines[abs]);
    startBodyFrom = abs + 1;
  }

  // Body: everything after headings, first “real” paragraph
  const body = lines
    .slice(startBodyFrom)
    .join("\n")
    .trim()
    .replace(/\n{3,}/g, "\n\n"); // normalize spacing

  return {
    title,
    subtitle,
    body: body || undefined,
    raw: text,
  };
}
