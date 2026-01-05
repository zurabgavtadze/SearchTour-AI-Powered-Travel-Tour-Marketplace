import AssistantChat from "@/src/components/AssistantChat/AssistantChat";

type Props = {
  searchParams?: Promise<Record<string, string | string[] | undefined>>;
};

export default async function AssistantPage({ searchParams }: Props) {
  const sp = (await searchParams) ?? {};
  const tourIdRaw = sp.tourId;
  const tourId = Array.isArray(tourIdRaw) ? tourIdRaw[0] : tourIdRaw;

  return (
    <main style={{ maxWidth: 900, margin: "0 auto", padding: "24px 16px" }}>
      <h1 style={{ fontSize: 28, fontWeight: 700, marginBottom: 12 }}>
        Ask the Assistant
      </h1>

      <p style={{ opacity: 0.8, marginBottom: 16 }}>
        Ask about tours, policies, logistics, or pricing.
        {tourId ? ` (Tour context: ${tourId})` : ""}
      </p>

      <AssistantChat tourId={tourId ?? null} />
    </main>
  );
}
