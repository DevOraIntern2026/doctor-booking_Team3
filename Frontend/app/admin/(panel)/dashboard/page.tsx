"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft, BarChart3, CalendarPlus, FileText, LayoutGrid, Search, Stethoscope, Users,
} from "lucide-react";
import { getAdminDoctors, getSpecialitiesCount } from "@/lib/admin";

const card = "rounded-2xl border border-[#D9E2EC] bg-white p-4";

export default function AdminDashboardPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [query, setQuery] = useState("");
  const [pending, setPending] = useState<number | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const [specialities, setSpecialities] = useState<number | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setName(localStorage.getItem("adminName") ?? "");
    const fail = () => setError("تعذر تحميل بعض البيانات");
    getAdminDoctors()
      .then((list) => {
        setPending(list.filter((d) => d.approval_status === "pending").length);
        setActive(list.filter((d) => d.approval_status === "accepted" && d.is_active).length);
      })
      .catch(fail);
    getSpecialitiesCount().then(setSpecialities).catch(fail);
  }, []);

  const search = (e: FormEvent) => {
    e.preventDefault();
    router.push(`/admin/doctors?q=${encodeURIComponent(query.trim())}`);
  };

  // null معناها إن الرقم لسه ما وصلش أو مفيش API ليه
  const stats = [
    { label: "إجمالي المواعيد", value: null, note: "محتاج API", icon: CalendarPlus },
    { label: "الأطباء النشطون", value: active, note: "حسابات معتمدة ونشطة", icon: Stethoscope },
    { label: "المستخدمون المسجلون", value: null, note: "محتاج API", icon: Users },
    { label: "التخصصات", value: specialities, note: "التخصصات المسجلة", icon: LayoutGrid },
  ];

  return (
    <div className="mx-auto flex max-w-[1020px] flex-col gap-8">
      <header>
        <h1 className="text-[24px] font-bold text-[#262626]">أهلًا، {name} في نبضة 👋</h1>
        <p className="text-[#667085]">إليك ملخص نشاط منصة نبضة وأهم المهام التي تحتاج إلى متابعتها اليوم.</p>
        <form onSubmit={search} className="mt-4 flex max-w-[600px] items-center gap-3 rounded-xl border border-[#D9E2EC] bg-white px-4">
          <Search className="size-5 text-[#667085]" />
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)}
            placeholder="ابحث عن الطبيب ..." aria-label="ابحث عن الطبيب"
            className="h-[56px] min-w-0 flex-1 bg-transparent outline-none" />
        </form>
        {error && <p role="alert" className="mt-3 text-red-600">{error}</p>}
      </header>

      <section>
        <h2 className="text-[24px] font-bold text-[#262626]">تحتاج إلى انتباهك</h2>
        <p className="mb-4 text-[#667085]">راجع المهام التي تتطلب إجراءً منك لضمان استمرار العمل على المنصة بسلاسة.</p>
        <div className={`${card} max-w-[500px]`}>
          <div className="flex items-start gap-3 border-b border-[#D9E2EC] pb-4">
            <span className="rounded-lg bg-[#E1F6F4] p-2 text-[#2E9A93]"><FileText className="size-6" /></span>
            <div className="flex-1">
              <p className="font-bold text-[#262626]">طلبات الأطباء الجديدة</p>
              <p className="text-[13px] text-[#667085]">طلبات انضمام تنتظر مراجعة بيانات الأطباء.</p>
            </div>
            <span className="text-[24px] font-bold text-[#2E9A93]">{pending ?? "—"}</span>
          </div>
          <Link href="/admin/doctors?status=pending" className="mt-4 flex items-center justify-end gap-2 font-bold text-[#2E9A93]">
            مراجعة الطلبات <ArrowLeft className="size-4" />
          </Link>
        </div>
      </section>

      <section>
        <h2 className="mb-4 text-[24px] font-bold text-[#262626]">نظرة عامة على المنصة</h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {stats.map(({ label, value, note, icon: Icon }) => (
            <div key={label} className={`${card} flex items-center justify-between gap-3`}>
              <div>
                <p className="text-[13px] text-[#667085]">{label}</p>
                <p className="text-[24px] font-bold text-[#262626]">{value ?? "—"}</p>
                <p className="text-[12px] text-[#2E9A93]">{note}</p>
              </div>
              <span className="rounded-xl bg-[#E1F6F4] p-3 text-[#2E9A93]"><Icon className="size-6" /></span>
            </div>
          ))}
        </div>
      </section>

      <section className={card}>
        <h2 className="text-[24px] font-bold text-[#262626]">نظرة عامة على المواعيد</h2>
        <p className="flex items-center gap-2 py-8 text-[#667085]">
          <BarChart3 className="size-5" /> الرسم البياني هيظهر لما الباك إند يوفر إحصائيات المواعيد.
        </p>
      </section>
    </div>
  );
}
