"use client";

import { usePathname } from "next/navigation";

import SiteFooter from "./SiteFooter";

export default function SiteFooterGate() {
  const pathname = usePathname();

  // Hide global footer on dashboard routes.
  if (pathname?.startsWith("/dashboard")) return null;

  return <SiteFooter />;
}
