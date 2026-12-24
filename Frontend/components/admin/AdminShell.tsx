import Image from "next/image";
import type { ReactNode } from "react";

// خلفية شاشات دخول الأدمن زي تصميم فيجما (sign admin)
export function AdminShell({ children, centered }: { children: ReactNode; centered?: boolean }) {
  return (
    <main
      dir="ltr"
      className={`relative flex min-h-screen items-center overflow-hidden bg-[#F7FAFC] font-cairo ${
        centered ? "justify-center" : "justify-center lg:justify-end"
      }`}
    >
      <Image src="/images/photo_1.jpg" alt="" fill priority className="object-cover" />
      <div
        className="absolute inset-0"
        style={{
          background:
            "linear-gradient(120deg, rgba(255,255,255,0.19) 10%, rgba(217,226,236,0.95) 70%)",
        }}
      />
      {!centered && (
        <div className="absolute left-6 top-6 h-[60px] w-[180px] lg:left-24 lg:top-[72px] lg:h-[76px] lg:w-[232px]">
          <Image src="/images/img3.png" alt="نبضة" fill priority className="object-contain" />
        </div>
      )}
      <section
        dir="rtl"
        className={`relative z-10 w-full px-4 py-28 ${centered ? "max-w-[590px]" : "max-w-[680px] lg:me-20"}`}
      >
        <div className="flex justify-center rounded-2xl border border-[#D9E2EC] bg-white/85 p-6 shadow-[-2px_2px_13px_rgba(1,31,70,0.08)]">
          {children}
        </div>
      </section>
    </main>
  );
}
