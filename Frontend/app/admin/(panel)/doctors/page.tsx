"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AdminDoctor, getAdminDoctors } from "@/lib/admin";

const STATUS = { pending: "قيد المراجعة", accepted: "معتمد", cancelled: "ملغي" };
const field = "h-11 rounded-lg border border-[#D9E2EC] bg-white px-3";

function Doctors() {
  const params = useSearchParams();
  const [query, setQuery] = useState(params.get("q") ?? "");
  const [status, setStatus] = useState(params.get("status") ?? "");
  const [doctors, setDoctors] = useState<AdminDoctor[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getAdminDoctors().then(setDoctors).catch(() => setError("تعذر تحميل الأطباء"));
  }, []);

  const q = query.trim().toLowerCase();
  const list = (doctors ?? []).filter(
    (d) =>
      (!status || d.approval_status === status) &&
      `${d.name ?? ""} ${d.email ?? ""} ${d.speciality ?? ""}`.toLowerCase().includes(q)
  );

  return (
    <div className="mx-auto flex max-w-[1020px] flex-col gap-5">
      <h1 className="text-[24px] font-bold text-[#262626]">الأطباء</h1>
      <div className="flex flex-wrap gap-3">
        <input type="search" value={query} onChange={(e) => setQuery(e.target.value)}
          placeholder="ابحث بالاسم أو البريد أو التخصص" aria-label="البحث عن طبيب"
          className={`${field} min-w-[220px] flex-1`} />
        <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="الحالة" className={field}>
          <option value="">كل الحالات</option>
          {Object.entries(STATUS).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </div>

      {error && <p role="alert" className="text-red-600">{error}</p>}
      {!doctors && !error && <p className="text-[#667085]">جارٍ التحميل...</p>}
      {doctors && list.length === 0 && <p className="text-[#667085]">لا يوجد أطباء مطابقين</p>}

      <ul className="flex flex-col gap-3">
        {list.map((d) => (
          <li key={d.doctor_id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D9E2EC] bg-white p-4">
            <div>
              <p className="font-bold text-[#262626]">{d.name ?? "بدون اسم"}</p>
              <p className="text-[13px] text-[#667085]">{d.speciality} · <bdi>{d.email}</bdi></p>
            </div>
            <span className="rounded-lg bg-[#E1F6F4] px-3 py-1 text-[13px] text-[#2E9A93]">
              {STATUS[d.approval_status] ?? d.approval_status}
              {!d.is_active && " · موقوف"}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function AdminDoctorsPage() {
  return (
    <Suspense>
      <Doctors />
    </Suspense>
  );
}
