"use client";

import { useEffect, useState, type ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3, Bell, CalendarPlus, House, LayoutGrid, LogOut, Stethoscope, Users,
} from "lucide-react";

// العناصر اللي من غير href لسه صفحاتها ما اتعملتش
const items = [
  { label: "الرئيسية", icon: House, href: "/admin/dashboard" },
  { label: "الأطباء", icon: Stethoscope, href: "/admin/doctors" },
  { label: "المرضى", icon: Users, href: "/admin/patients" },
  { label: "المواعيد", icon: CalendarPlus, href: "/admin/appointments" },
  { label: "التخصصات", icon: LayoutGrid, href: "/admin/specialties" },
  { label: "التقارير والتحليلات", icon: BarChart3 },
  { label: "الإشعارات", icon: Bell },
];

const row = "flex shrink-0 items-center gap-3 rounded-xl px-4 py-3 text-[16px]";

export default function AdminPanelLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (localStorage.getItem("adminToken")) setReady(true);
    else router.replace("/admin/login");
  }, [router]);

  if (!ready) return null;

  const logout = () => {
    localStorage.removeItem("adminToken");
    localStorage.removeItem("adminName");
    router.replace("/admin/login");
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#F7FAFC] font-cairo lg:flex-row">
      <aside className="flex shrink-0 flex-col gap-4 border-[#D9E2EC] bg-white p-4 shadow-sm lg:sticky lg:top-0 lg:h-screen lg:w-[270px] lg:border-l lg:p-8">
        <Image src="/logo.svg" alt="نبضة" width={180} height={70} className="self-center" />
        <nav className="flex gap-1 overflow-x-auto lg:flex-col">
          {items.map(({ label, icon: Icon, href }) =>
            href ? (
              <Link
                key={label}
                href={href}
                aria-current={pathname === href ? "page" : undefined}
                className={`${row} ${
                  pathname === href
                    ? "border-r-4 border-[#2E9A93] bg-[#E1F6F4] text-[#2E9A93]"
                    : "text-[#667085] hover:bg-[#F7FAFC]"
                }`}
              >
                <Icon className="size-5" />
                {label}
              </Link>
            ) : (
              <span key={label} aria-disabled="true" title="قريبًا" className={`${row} text-[#B9B9B9]`}>
                <Icon className="size-5" />
                {label}
              </span>
            )
          )}
        </nav>
        <button type="button" onClick={logout} className={`${row} text-[#667085] lg:mt-auto`}>
          <LogOut className="size-5" />
          تسجيل الخروج
        </button>
      </aside>
      <main className="min-w-0 flex-1 px-4 py-8 lg:px-10">{children}</main>
    </div>
  );
}
