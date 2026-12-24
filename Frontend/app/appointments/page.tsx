// Frontend/app/appointments/page.tsx
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CalendarPlus, Clock, MapPin, User } from "lucide-react";
import {
  Appointment,
  AuthError,
  cancelAppointment,
  getMyAppointments,
} from "@/lib/appointments";

type Tab = "upcoming" | "past";

const STATUS = {
  upcoming: { label: "مؤكد", style: "bg-[#EDFAED] text-[#2E8B32]" },
  completed: { label: "مكتمل", style: "bg-[#E6EEF9] text-[#0151C4]" },
  missed: { label: "لم يتم الحضور", style: "bg-[#FFF4E5] text-[#A15C00]" },
  cancelled: { label: "ملغي", style: "bg-[#FDECEC] text-[#B42318]" },
};

// التاريخ والوقت جايين من الـ API كنص، فبنعرضهم بـ UTC عشان اليوم ما يتغيرش
function formatDate(date: string) {
  return new Intl.DateTimeFormat("ar-EG-u-nu-latn", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${date}T00:00:00Z`));
}

function formatTime(time: string) {
  const [h, m] = time.split(":").map(Number);
  return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "ص" : "م"}`;
}

export default function AppointmentsPage() {
  const router = useRouter();
  const [tab, setTab] = useState<Tab>("upcoming");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [items, setItems] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [openId, setOpenId] = useState("");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError("");
    getMyAppointments(tab, page)
      .then((res) => {
        if (ignore) return;
        setItems(res.data);
        setTotalPages(res.meta.total_pages || 1);
      })
      .catch((err) => {
        if (ignore) return;
        if (err instanceof AuthError) router.replace("/login");
        else setError("تعذر تحميل المواعيد، حاول مرة أخرى");
      })
      .finally(() => !ignore && setLoading(false));
    return () => {
      ignore = true;
    };
  }, [tab, page, reload, router]);

  const cancel = async (id: string) => {
    if (!window.confirm("هل تريد إلغاء هذا الموعد؟")) return;
    try {
      await cancelAppointment(id);
      setPage(1);
      setReload((n) => n + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر إلغاء الموعد");
    }
  };

  return (
    <main dir="rtl" className="min-h-screen bg-[#F7FAFC] font-cairo">
      <div className="mx-auto flex w-full max-w-[1248px] flex-col gap-6 px-4 py-8">
        <h1 className="text-[24px] font-bold text-[#262626]">مواعيدي</h1>

        <div className="flex w-full max-w-[552px] gap-2 rounded-2xl border border-[#D9E2EC] bg-white p-2">
          {(["upcoming", "past"] as const).map((t) => (
            <button
              key={t}
              type="button"
              aria-pressed={tab === t}
              onClick={() => {
                setTab(t);
                setPage(1);
              }}
              className={`h-10 flex-1 rounded-lg ${
                tab === t ? "bg-[#0151C4] font-bold text-white" : "text-[#667085]"
              }`}
            >
              {t === "upcoming" ? "القادمة" : "السابقة"}
            </button>
          ))}
        </div>

        {error && <p role="alert" className="text-red-600">{error}</p>}

        {loading ? (
          <p className="text-[#667085]">جارٍ تحميل المواعيد...</p>
        ) : items.length === 0 && !error ? (
          <div className="rounded-2xl border border-[#D9E2EC] bg-white p-8 text-center">
            <p className="mb-3 text-[#667085]">
              {tab === "upcoming" ? "لا توجد مواعيد قادمة" : "لا توجد مواعيد سابقة"}
            </p>
            <Link href="/doctors" className="font-bold text-[#0151C4]">احجز موعدًا</Link>
          </div>
        ) : (
          <ul className="flex flex-col gap-4">
            {items.map((a) => {
              const d = a.doctor;
              const open = openId === a.id;
              return (
                <li key={a.id} className="rounded-2xl border border-[#D9E2EC] bg-white p-5">
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
                    <div className="flex size-24 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-[#E6EEF9]">
                      {d?.image ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={d.image} alt="" className="size-full object-cover object-top" />
                      ) : (
                        <User className="size-8 text-[#667085]" />
                      )}
                    </div>

                    <div className="flex flex-1 flex-col gap-2">
                      <div className="flex flex-wrap items-center gap-4">
                        <p className="text-[18px] font-bold text-[#262626]">
                          {d?.full_name ?? "طبيب غير متاح"}
                        </p>
                        <span className={`rounded-lg px-3 py-1 text-[12px] ${STATUS[a.status].style}`}>
                          {STATUS[a.status].label}
                        </span>
                      </div>
                      <p className="text-[14px] text-[#262626]">{d?.title ?? d?.speciality}</p>
                      <div className="flex flex-wrap gap-4 text-[14px] text-[#667085]">
                        <span className="flex items-center gap-1">
                          <CalendarPlus className="size-4" />
                          {formatDate(a.appointment_date)}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="size-4" />
                          {formatTime(a.appointment_time)}
                        </span>
                        <span className="flex items-center gap-1">
                          <MapPin className="size-4" />
                          {[d?.area, d?.governorate].filter(Boolean).join("، ")}
                        </span>
                      </div>
                    </div>

                    <button
                      type="button"
                      aria-expanded={open}
                      onClick={() => setOpenId(open ? "" : a.id)}
                      className="h-10 rounded-lg border border-[#0151C4] px-4 text-[#0151C4]"
                    >
                      {open ? "إخفاء التفاصيل" : "عرض التفاصيل"}
                    </button>
                  </div>

                  {open && (
                    <div className="mt-4 flex flex-col gap-2 border-t border-[#D9E2EC] pt-4 text-[14px] text-[#262626]">
                      <p>رقم الحجز: <bdi>{a.booking_reference}</bdi></p>
                      <p>العيادة: {d?.clinic_name ?? "غير محددة"}</p>
                      <p>العنوان: {d?.clinic_address ?? "غير محدد"}</p>
                      {a.notes && <p>ملاحظتك: {a.notes}</p>}
                      {a.status === "upcoming" && (
                        <button type="button" onClick={() => cancel(a.id)} className="self-start text-red-600">
                          إلغاء الموعد
                        </button>
                      )}
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}

        {totalPages > 1 && (
          <div className="flex items-center justify-center gap-4">
            <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)} className="disabled:opacity-40">
              السابق
            </button>
            <span>{page} من {totalPages}</span>
            <button type="button" disabled={page >= totalPages} onClick={() => setPage(page + 1)} className="disabled:opacity-40">
              التالي
            </button>
          </div>
        )}
      </div>
    </main>
  );
}
