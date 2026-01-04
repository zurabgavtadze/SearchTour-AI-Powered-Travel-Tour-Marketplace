"use client";

import { usePathname } from "next/navigation";

import SiteHeader from "./SiteHeader";

export default function SiteHeaderGate() {
  const pathname = usePathname();

  // Hide global header on dashboard routes.
  if (pathname?.startsWith("/dashboard")) return null;

  return <SiteHeader />;
}
