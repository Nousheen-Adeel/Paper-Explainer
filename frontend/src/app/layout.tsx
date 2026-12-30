import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import Providers from "@/components/Providers";
import { IBM_Plex_Mono, Lora, Noto_Naskh_Arabic, Noto_Nastaliq_Urdu, Noto_Sans } from "next/font/google";
import "./globals.css";

// Fonts are downloaded at BUILD time and served from our own domain: no render-blocking request to Google,
// no layout jump, and `display: "swap"` shows text immediately. Only the weights we really use are included.
const urdu = Noto_Nastaliq_Urdu({ subsets: ["arabic"], weight: ["400", "500", "700"], display: "swap", variable: "--f-ur" });
const arabic = Noto_Naskh_Arabic({ subsets: ["arabic"], weight: ["400", "600"], display: "swap", variable: "--f-ar" });   // for papers printed in Arabic
const sans = Noto_Sans({ subsets: ["latin"], weight: ["400", "600", "700"], display: "swap", variable: "--f-sans" });
const mono = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "600"], display: "swap", variable: "--f-mono" });
const serif = Lora({ subsets: ["latin"], weight: ["400", "600"], display: "swap", variable: "--f-serif" });

export const metadata: Metadata = {
  title: "سمجھ نامہ | Paper Explainer",
  description: "Photograph any paper and read it in Urdu, Roman Urdu or English, in the same layout, with a plain summary.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ur" dir="rtl" data-th="light" className={`${urdu.variable} ${arabic.variable} ${sans.variable} ${mono.variable} ${serif.variable}`}>
      <body data-lang="ur">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
