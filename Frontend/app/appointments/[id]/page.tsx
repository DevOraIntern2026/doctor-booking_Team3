"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Info, MapPin, User } from "lucide-react";
import {
  Appointment,
  AuthError,
  cancelAppointment,
  formatDate,
  formatTime,
  getAppointment,
} from "@/lib/appointments";

const button = "flex h-12 w-full items-center justify-center gap-2 rounded-xl";

export default function AppointmentDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [a, setA] = useState<Appointment | null>(null);
  const [error, setError] = useState("");
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    let ignore = false;
    getAppointment(id)
      .then((res) => !ignore && setA(res.data))
      .catch((err) => {
        if (ignore) return;
        if (err instanceof AuthError) router.replace("/login");
        else setError("تعذر تحميل تفاصيل الموعد");
      });
    return () => {
      ignore = true;
    };
  }, [id, router]);

  const cancel = async () => {
    if (!a || !window.confirm("هل تريد إلغاء هذا الموعد؟")) return;
    setCancelling(true);
    setError("");
    try {
      await cancelAppointment(a.id);
      setA({ ...a, status: "cancelled" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر إلغاء الموعد");
    } finally {
      setCancelling(false);
    }
  };

  const d = a?.doctor;
  const clinic = [d?.clinic_name, d?.clinic_address, d?.area, d?.governorate]
    .filter(Boolean)
    .join("، ");
  const rows = a
    ? [
        ["التاريخ", formatDate(a.appointment_date)],
        ["الوقت", formatTime(a.appointment_time)],
        ["العيادة", clinic || "غير محددة"],
        ["سعر الاستشارة", d?.consultation_fee != null ? `${d.consultation_fee} جنيه` : "غير محدد"],
        ["رقم الحجز", a.booking_reference],
        ...(a.notes ? [["ملاحظتك", a.notes]] : []),
      ]
    : [];

  return (
    <main dir="rtl" className="min-h-screen bg-[#F7FAFC] font-cairo">
      <div className="mx-auto flex w-full max-w-[710px] flex-col gap-4 px-4 py-8">
        <nav className="flex gap-2 text-[14px]">
          <Link href="/appointments" className="text-[#667085]">مواعيدي</Link>
          <span aria-hidden>‹</span>
          <span className="text-[#262626]">تفاصيل الموعد</span>
        </nav>

        {error && <p role="alert" className="text-red-600">{error}</p>}
        {!a && !error && <p className="text-[#667085]">جارٍ التحميل...</p>}

        {a && (
          <>
            <div className="rounded-2xl border border-[#D9E2EC] bg-white p-5">
              <div className="flex items-center gap-3 border-b border-[#D9E2EC] pb-5">
                <div className="flex size-[72px] shrink-0 items-center justify-center overflow-hidden rounded-xl bg-[#E6EEF9]">
                  {d?.image ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={d.image} alt="" className="size-full object-cover object-top" />
                  ) : (
                    <User className="size-7 text-[#667085]" />
                  )}
                </div>
                <div>
                  <p className="text-[18px] font-bold text-[#262626]">{d?.full_name ?? "طبيب غير متاح"}</p>
                  <p className="text-[14px] text-[#262626]">{d?.title ?? d?.speciality}</p>
                </div>
              </div>

              <dl>
                {rows.map(([label, value]) => (
                  <div key={label} className="flex min-h-[50px] items-center justify-between gap-4 border-b border-[#D9E2EC] py-2 last:border-b-0">
                    <dt className="shrink-0 text-[14px] text-[#667085]">{label}</dt>
                    <dd className="text-end text-[16px] font-medium text-[#262626]">
                      <bdi>{value}</bdi>
                    </dd>
                  </div>
                ))}
              </dl>
            </div>

            {a.status === "upcoming" && (
              <p className="flex items-center gap-3 rounded-xl bg-[#E6EEF9] p-4 text-[14px] text-[#262626]">
                <Info className="size-5 shrink-0 text-[#0151C4]" />
                الدفع في العيادة. مش هيتم خصم أي مبلغ دلوقتي.
              </p>
            )}
            {a.status === "cancelled" && <p className="text-center text-[#B42318]">تم إلغاء هذا الموعد</p>}

            <Link href="/" className={`${button} bg-[#0151C4] font-bold text-white`}>
              العودة للرئيسية
            </Link>

            {clinic && (
              <a
                href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(clinic)}`}
                target="_blank"
                rel="noreferrer"
                className={`${button} border border-[#D9E2EC] bg-white text-[#667085]`}
              >
                <MapPin className="size-5" />
                عرض موقع العيادة
              </a>
            )}

            {a.status === "upcoming" && (
              <>
                <button type="button" onClick={cancel} disabled={cancelling} className={`${button} border border-[#D9E2EC] text-[#C0103C] disabled:opacity-50`}>
                  {cancelling ? "جارٍ الإلغاء..." : "إلغاء الموعد"}
                </button>
                <p className="text-center text-[12px] text-[#667085]">
                  للإلغاء، يُفضل التواصل مع العيادة مباشرةً قبل 24 ساعة من الموعد.
                </p>
              </>
            )}
          </>
        )}
      </div>
    </main>
  );
}
