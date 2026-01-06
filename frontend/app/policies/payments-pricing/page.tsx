import Link from "next/link";
import styles from "./PaymentsPricing.module.css";
import { readMarkdown } from "@/src/lib/docs/readMarkdown";
import { Markdown } from "@/src/components/Markdown/Markdown";

export default async function PaymentsPricingPage() {
  const md = await readMarkdown("policies/payments-pricing.md");

  return (
    <main style={{ maxWidth: 860, margin: "0 auto", padding: "24px 16px" }}>
      <Markdown source={md} />
    </main>
  );
}
