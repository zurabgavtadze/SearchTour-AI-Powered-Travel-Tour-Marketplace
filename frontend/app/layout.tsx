import "./globals.css";

import type { ReactNode } from "react";

import { Inter, Lora, Montserrat } from "next/font/google";

import SiteHeaderGate from "src/components/SiteHeader/SiteHeaderGate";
import SiteFooterGate from "src/components/SiteFooter/SiteFooterGate";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-inter",
  display: "swap",
});

const montserrat = Montserrat({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-montserrat",
  display: "swap",
});

const lora = Lora({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-lora",
  display: "swap",
});

export const metadata = {
  title: "SearchTour",
  description: "SearchTour – curated tours and local dashboard",
};

export default function RootLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${montserrat.variable} ${lora.variable}`}
    >
      <body>
        <SiteHeaderGate />
        {children}
        <SiteFooterGate />
      </body>
    </html>
  )
}
