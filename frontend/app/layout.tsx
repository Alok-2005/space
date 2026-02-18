import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ASTRARAKSHAK | Agentic Self-Healing Satellite Orchestrator",
  description: "AI-powered satellite mission assurance platform with autonomous FDIR capabilities",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">
        {children}
      </body>
    </html>
  );
}