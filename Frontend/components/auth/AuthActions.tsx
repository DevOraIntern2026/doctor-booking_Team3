"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { CalendarDays, ChevronDown, LogOut, ShieldCheck, User } from "lucide-react";
import { getToken } from "@/lib/api";

export function AuthActions({ mobile, onNavigate }: { mobile?: boolean; onNavigate?: () => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const [loggedIn, setLoggedIn] = useState(false);
  const [open, setOpen] = useState(false);

  // نراجع حالة الدخول مع كل تغيير صفحة (مثلاً بعد تسجيل الدخول)
  useEffect(() => {
    setLoggedIn(Boolean(getToken()));
    setOpen(false);
  }, [pathname]);

  const logout = () => {
    try {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
    } catch {}
    setLoggedIn(false);
    setOpen(false);
    onNavigate?.();
    router.push("/login");
  };

  const links = (
    <>
      <Link href="/profile" onClick={onNavigate} className="flex items-center gap-2 px-4 py-3 hover:bg-[#F7FAFC]">
        <User className="size-4" /> بياناتي
      </Link>
      <Link href="/appointments" onClick={onNavigate} className="flex items-center gap-2 px-4 py-3 hover:bg-[#F7FAFC]">
        <CalendarDays className="size-4" /> مواعيدي
      </Link>
      <Link href="/insurance" onClick={onNavigate} className="flex items-center gap-2 px-4 py-3 hover:bg-[#F7FAFC]">
        <ShieldCheck className="size-4" /> تأميني الطبي
      </Link>
      <button type="button" onClick={logout} className="flex w-full items-center gap-2 px-4 py-3 hover:bg-[#F7FAFC]">
        <LogOut className="size-4" /> خروج
      </button>
    </>
  );

  if (mobile) {
    return loggedIn ? (
      <div className="flex flex-col font-cairo text-sm text-[#555555]">{links}</div>
    ) : (
      <>
        <Link href="/admin" onClick={onNavigate} className="border-b border-gray-100 py-4 text-right font-cairo text-sm font-medium text-[#A9B4C6]">
          ادارة نبضة
        </Link>
        <Link href="/login" onClick={onNavigate} className="mt-4 mb-2 flex items-center justify-center rounded-md bg-[#0151C4] py-3 text-sm font-medium text-white">
          ادخل معنا
        </Link>
      </>
    );
  }

  const mainButton =
    "flex h-[40px] min-w-[100px] items-center justify-center rounded-[8px] bg-[#0151C4] px-5 font-cairo text-[13px] font-bold text-white hover:bg-[#0143A3]";

  return (
    <div className="hidden items-center gap-5 lg:flex">
      {loggedIn ? (
        <>
          <div className="relative">
            <button
              type="button"
              aria-label="قائمة الحساب"
              aria-expanded={open}
              onClick={() => setOpen(!open)}
              className="flex items-center gap-1 text-[#0151C4]"
            >
              <span className="flex size-10 items-center justify-center rounded-full bg-[#E6EEF9]">
                <User className="size-5" />
              </span>
              <ChevronDown className={`size-4 ${open ? "rotate-180" : ""}`} />
            </button>
            {open && (
              <div className="absolute left-0 top-12 w-44 overflow-hidden rounded-lg border border-[#D9E2EC] bg-white font-cairo text-[13px] text-[#555555] shadow-md">
                {links}
              </div>
            )}
          </div>
          <Link href="/doctors" className={mainButton}>احجز موعدا</Link>
        </>
      ) : (
        <>
          <Link href="/admin" className="font-cairo text-[12px] font-medium text-[#A9B4C6] hover:text-[#0151C4]">
            ادارة نبضة
          </Link>
          <Link href="/login" className="font-cairo text-[13px] font-medium text-[#555555] hover:text-[#0151C4]">
            تسجيل الدخول
          </Link>
          <Link href="/register" className={mainButton}>احجز موعدا</Link>
        </>
      )}
    </div>
  );
}
