"use client";

import { useEffect, useState } from "react";
import {
  type AdminAppointment,
  type AppointmentStatus,
  getAdminAppointments,
} from "@/lib/admin";
import { Pager } from "@/components/admin/Pager";

const field = "h-11 rounded-lg border border-[#D9E2EC] bg-white px-3";

const STATUS: Record<AppointmentStatus, { label: string; cls: string }> = {
  upcoming: { label: "قادم", cls: "bg-[#E6EEF9] text-[#0151C4]" },
  completed: { label: "مكتمل", cls: "bg-[#E1F6F4] text-[#2E9A93]" },
  missed: { label: "فائت", cls: "bg-[#FFF3E0] text-[#E65100]" },
  cancelled: { label: "ملغي", cls: "bg-[#F2F4F7] text-[#667085]" },
};

export default function AdminAppointmentsPage() {
  const [status, setStatus] = useState("");
  const [date, setDate] = useState("");
  const [page, setPage] = useState(1);
  const [items, setItems] = useState<AdminAppointment[] | null>(null);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    getAdminAppointments({ status, date, page })
      .then((r) => {
        if (cancelled) return;
        setError("");
        setItems(r.data);
        setTotal(r.meta.total);
        setTotalPages(r.meta.total_pages);
      })
      .catch(() => {
        if (!cancelled) setError("تعذر تحميل المواعيد");
      });
    return () => {
      cancelled = true;
    };
  }, [status, date, page]);

  return (
    <div className="mx-auto flex max-w-[1020px] flex-col gap-5">
      <div>
        <h1 className="text-[24px] font-bold text-[#262626]">المواعيد</h1>
        {items && <p className="text-[14px] text-[#667085]">{total} موعد</p>}
      </div>

      <div className="flex flex-wrap gap-3">
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          aria-label="الحالة"
          className={field}
        >
          <option value="">كل الحالات</option>
          {Object.entries(STATUS).map(([value, { label }]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
        <input
          type="date"
          dir="ltr"
          value={date}
          onChange={(e) => {
            setDate(e.target.value);
            setPage(1);
          }}
          aria-label="التاريخ"
          className={field}
        />
        {(status || date) && (
          <button
            type="button"
            onClick={() => {
              setStatus("");
              setDate("");
              setPage(1);
            }}
            className="h-11 rounded-lg border border-[#D9E2EC] bg-white px-4 text-[14px] text-[#667085] hover:bg-[#F7FAFC]"
          >
            مسح الفلاتر
          </button>
        )}
      </div>

      {error && (
        <p role="alert" className="text-red-600">
          {error}
        </p>
      )}
      {!items && !error && <p className="text-[#667085]">جارٍ التحميل...</p>}
      {items && items.length === 0 && <p className="text-[#667085]">لا توجد مواعيد مطابقة</p>}

      <ul className="flex flex-col gap-3">
        {items?.map((a) => {
          const s = STATUS[a.status];
          return (
            <li
              key={a.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D9E2EC] bg-white p-4"
            >
              <div>
                <p className="font-bold text-[#262626]">
                  {a.patient?.full_name ?? "مريض محذوف"}
                  <span className="mx-2 font-normal text-[#667085]">←</span>
                  {a.doctor?.full_name ? `د. ${a.doctor.full_name}` : "طبيب محذوف"}
                </p>
                <p className="text-[13px] text-[#667085]">
                  {[a.doctor?.speciality, a.doctor?.clinic_name].filter(Boolean).join(" · ")}
                </p>
                <p className="text-[13px] text-[#667085]">
                  <bdi>{a.appointment_date}</bdi> · <bdi>{a.appointment_time}</bdi> · رقم الحجز{" "}
                  <bdi>{a.booking_reference}</bdi>
                </p>
              </div>
              <span className={`rounded-lg px-3 py-1 text-[13px] ${s?.cls ?? ""}`}>
                {s?.label ?? a.status}
              </span>
            </li>
          );
        })}
      </ul>

      <Pager page={page} totalPages={totalPages} onChange={setPage} />
    </div>
  );
}
