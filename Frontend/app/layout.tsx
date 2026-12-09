import type { Metadata } from "next";
import { Cairo } from "next/font/google";
import Navbar from "@/components/Navbar";
import "./globals.css";
import ConditionalFooter from "@/components/ConditionalFooter";
const cairo = Cairo({
  subsets: ["arabic"],
  weight: ["500", "700"],
  variable: "--font-cairo",
  display: "swap",
});

export const metadata: Metadata = {
  title: "نبضة",
  description: "نبضة",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ar" dir="rtl">
      <body
        className={`
          ${cairo.variable}
          min-h-screen
          bg-[#F7FAFC]
          font-cairo
        `}
      >
        <Navbar />

        {children}
         <ConditionalFooter />
      </body>
    </html>
  );
}