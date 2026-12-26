"use client";

import { useEffect, useState } from "react";
import { type AdminPatient, getAdminPatients } from "@/lib/admin";
import { Pager } from "@/components/admin/Pager";

const field = "h-11 rounded-lg border border-[#D9E2EC] bg-white px-3";
const GENDER = { male: "ذكر", female: "أنثى" };

export default function AdminPatientsPage() {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [patients, setPatients] = useState<AdminPatient[] | null>(null);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [error, setError] = useState("");

  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(query.trim());
      setPage(1);
    }, 400);
    return () => clearTimeout(t);
  }, [query]);

  useEffect(() => {
    let cancelled = false;
    getAdminPatients({ q: search, page })
      .then((r) => {
        if (cancelled) return;
        setError("");
        setPatients(r.data);
        setTotal(r.meta.total);
        setTotalPages(r.meta.total_pages);
      })
      .catch(() => {
        if (!cancelled) setError("تعذر تحميل المرضى");
      });
    return () => {
      cancelled = true;
    };
  }, [search, page]);

  return (
    <div className="mx-auto flex max-w-[1020px] flex-col gap-5">
      <div>
        <h1 className="text-[24px] font-bold text-[#262626]">المرضى</h1>
        {patients && <p className="text-[14px] text-[#667085]">{total} مريض</p>}
      </div>

      <input
        type="search"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="ابحث بالاسم أو البريد أو رقم الهاتف"
        aria-label="البحث عن مريض"
        className={`${field} w-full`}
      />

      {error && (
        <p role="alert" className="text-red-600">
          {error}
        </p>
      )}
      {!patients && !error && <p className="text-[#667085]">جارٍ التحميل...</p>}
      {patients && patients.length === 0 && <p className="text-[#667085]">لا يوجد مرضى مطابقين</p>}

      <ul className="flex flex-col gap-3">
        {patients?.map((p) => (
          <li
            key={p.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D9E2EC] bg-white p-4"
          >
            <div>
              <p className="font-bold text-[#262626]">{p.full_name}</p>
              <p className="text-[13px] text-[#667085]">
                <bdi>{p.email}</bdi>
                {p.phone && (
                  <>
                    {" · "}
                    <bdi>{p.phone}</bdi>
                  </>
                )}
              </p>
              <p className="text-[13px] text-[#667085]">
                {[p.gender && GENDER[p.gender], p.governorate].filter(Boolean).join(" · ") ||
                  "بيانات غير مكتملة"}
              </p>
            </div>
            <div className="flex items-center gap-3 text-[13px]">
              <span className="rounded-lg bg-[#E1F6F4] px-3 py-1 text-[#2E9A93]">
                {p.appointments_count} موعد
              </span>
              <span className="text-[#667085]">
                انضم في <bdi>{p.joined_at.slice(0, 10)}</bdi>
              </span>
            </div>
          </li>
        ))}
      </ul>

      <Pager page={page} totalPages={totalPages} onChange={setPage} />
    </div>
  );
}
