"use client";

import { usePathname } from "next/navigation";
import Footer from "@/components/Footer";

export default function ConditionalFooter() {
  const pathname = usePathname();

  const isQuestionScreen =
    pathname === "/questions" ||
    pathname.startsWith("/questions/");

  if (isQuestionScreen || pathname.startsWith("/admin")) {
    return null;
  }

  return <Footer />;
}