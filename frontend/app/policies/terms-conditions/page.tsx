import styles from "./TermsConditions.module.css";

import { readMarkdown } from "@/src/lib/docs/readMarkdown";
import { Markdown } from "@/src/components/Markdown/Markdown";

export default async function TermsConditionsPage() {
  const md = await readMarkdown("policies/terms-conditions.md");

  return (
    <main style={{ maxWidth: 860, margin: "0 auto", padding: "24px 16px" }}>
      <Markdown source={md} />
    </main>
  );
}
