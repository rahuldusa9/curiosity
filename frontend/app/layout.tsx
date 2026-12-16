import type { Metadata, Viewport } from "next";
import { JetBrains_Mono, Newsreader, Plus_Jakarta_Sans } from "next/font/google";
import "katex/dist/katex.min.css";
import { AppShell } from "@/components/navigation/AppShell";
import "./globals.css";

const editorialFont = Newsreader({
  subsets: ["latin"],
  variable: "--font-editorial",
  display: "swap",
});

const sansFont = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const monoFont = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Curiosity — Discover something worth knowing",
  description:
    "Personalized educational knowledge discovery powered by machine learning and dynamic editorial visual design.",
  applicationName: "Curiosity",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "Curiosity",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#FAF7F2",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${editorialFont.variable} ${sansFont.variable} ${monoFont.variable}`}
    >
      <body suppressHydrationWarning className="font-sans antialiased">
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
