"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AdminDoctor, getAdminDoctors, setDoctorStatus } from "@/lib/admin";

type Action = "accept" | "cancel" | "activate" | "deactivate";

const STATUS = { pending: "قيد المراجعة", accepted: "معتمد", cancelled: "ملغي" };
const field = "h-11 rounded-lg border border-[#D9E2EC] bg-white px-3";

const CONFIRM: Partial<Record<Action, string>> = {
  cancel: "رفض هذا الطبيب؟",
  deactivate: "إيقاف حساب هذا الطبيب؟ لن يظهر للمرضى.",
};

const btn = "h-9 rounded-lg border px-4 text-[14px] disabled:opacity-60";
const btnPrimary = `${btn} border-[#2E9A93] bg-[#2E9A93] text-white hover:bg-[#278780]`;
const btnGhost = `${btn} border-[#D9E2EC] text-[#667085] hover:bg-[#F7FAFC]`;

function Doctors() {
  const params = useSearchParams();
  const [query, setQuery] = useState(params.get("q") ?? "");
  const [status, setStatus] = useState(params.get("status") ?? "");
  const [doctors, setDoctors] = useState<AdminDoctor[] | null>(null);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState("");

  const load = useCallback(() => {
    getAdminDoctors()
      .then(setDoctors)
      .catch(() => setError("تعذر تحميل الأطباء"));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const run = async (d: AdminDoctor, action: Action) => {
    const message = CONFIRM[action];
    if (message && !window.confirm(message)) return;
    setBusyId(d.doctor_id);
    setError("");
    try {
      await setDoctorStatus(d.doctor_id, action);
      load();
    } catch (err) {
      setError(err instanceof Error && err.message ? err.message : "تعذر تنفيذ العملية");
    } finally {
      setBusyId("");
    }
  };

  const q = query.trim().toLowerCase();
  const list = (doctors ?? []).filter(
    (d) =>
      (!status || d.approval_status === status) &&
      `${d.name ?? ""} ${d.email ?? ""} ${d.speciality ?? ""}`.toLowerCase().includes(q)
  );

  return (
    <div className="mx-auto flex max-w-[1020px] flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-[24px] font-bold text-[#262626]">الأطباء</h1>
        <Link
          href="/admin/doctors/new"
          className="flex h-11 items-center rounded-lg bg-[#2E9A93] px-5 text-[16px] font-medium text-white hover:bg-[#278780]"
        >
          إضافة طبيب
        </Link>
      </div>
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
        {list.map((d) => {
          const busy = busyId === d.doctor_id;
          return (
            <li key={d.doctor_id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D9E2EC] bg-white p-4">
              <div>
                <p className="font-bold text-[#262626]">{d.name ?? "بدون اسم"}</p>
                <p className="text-[13px] text-[#667085]">{d.speciality} · <bdi>{d.email}</bdi></p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-lg bg-[#E1F6F4] px-3 py-1 text-[13px] text-[#2E9A93]">
                  {STATUS[d.approval_status] ?? d.approval_status}
                  {!d.is_active && " · موقوف"}
                </span>

                {d.approval_status !== "accepted" && (
                  <button type="button" disabled={busy} onClick={() => run(d, "accept")} className={btnPrimary}>
                    قبول
                  </button>
                )}
                {d.approval_status === "pending" && (
                  <button type="button" disabled={busy} onClick={() => run(d, "cancel")} className={btnGhost}>
                    رفض
                  </button>
                )}
                {d.approval_status === "accepted" &&
                  (d.is_active ? (
                    <button type="button" disabled={busy} onClick={() => run(d, "deactivate")} className={btnGhost}>
                      إيقاف
                    </button>
                  ) : (
                    <button type="button" disabled={busy} onClick={() => run(d, "activate")} className={btnPrimary}>
                      تفعيل
                    </button>
                  ))}
              </div>
            </li>
          );
        })}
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
