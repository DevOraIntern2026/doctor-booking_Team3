"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CalendarPlus, Check, Clock, Info, MapPin, User } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { apiPost, getToken } from "@/lib/api";
import { BookingStepper } from "./BookingStepper";
import { Insurance, insuranceRequest, isUsable } from "@/lib/insurance";
import { to24h } from "@/lib/appointments";

/** البيانات اللي صفحة بروفايل الدكتور بتحفظها قبل ما تحوّل لـ /booking */
export type BookingDraft = {
  doctorId: string | number;
  doctorName: string;
  specialty: string;
  image?: string;
  date: string; // "YYYY-MM-DD" زي ما بيرجع من /schedule
  time: string; // الـ slot زي ما هو، مثلاً "7:30 PM"
  clinic: string;
  price: number; // سعر الكشف بالجنيه
};

const DRAFT_KEY = "bookingDraft";

const arabicDays = ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"];
const arabicMonths = [
  "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
  "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
];

function formatDayLabel(date: string): string {
  const [y, m, d] = date.split("-").map(Number);
  const dayName = arabicDays[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
  return `${dayName} ${d} ${arabicMonths[m - 1]}`;
}

function formatTime(time: string): string {
  return time.replace("AM", "ص").replace("PM", "م");
}

const card =
  "rounded-2xl border border-[#D9E2EC] bg-white p-5 shadow-[1px_2px_10px_rgba(1,31,70,0.04)]";
const primaryBtn =
  "h-12 w-full rounded-[12px] bg-[#0151C4] text-[16px] font-medium text-white hover:bg-[#0151C4]/90";
const linkBtn =
  "p-2 text-center text-[16px] text-[#667085] transition-colors hover:text-[#262626]";

function readDraft(): BookingDraft | null {
  try {
    const raw = sessionStorage.getItem(DRAFT_KEY);
    return raw ? (JSON.parse(raw) as BookingDraft) : null;
  } catch {
    return null;
  }
}



function DoctorHeader({ d }: { d: BookingDraft }) {
  return (
    <div className="flex items-center gap-3 border-b border-[#D9E2EC] pb-5">
      <div className="size-[72px] shrink-0 overflow-hidden rounded-xl border border-[#D9E2EC] bg-[#E6EEF9]">
        {d.image ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={d.image} alt={d.doctorName} className="size-full object-cover object-top" />
        ) : (
          <User className="m-6 size-6 text-[#667085]" />
        )}
      </div>
      <div className="flex flex-col gap-2.5">
        <p className="text-[18px] font-bold leading-[1.44] text-[#262626]">{d.doctorName}</p>
        <p className="text-[14px] text-[#262626]">{d.specialty}</p>
      </div>
    </div>
  );
}

function IconRow({ icon: Icon, label, value }: { icon: LucideIcon; label: string; value: string }) {
  return (
    <div className="flex items-center gap-2.5">
      <span className="flex shrink-0 rounded-lg bg-[#D9E5F6] p-2">
        <Icon className="size-6 text-[#0151C4]" />
      </span>
      <div className="flex flex-col gap-1">
        <span className="text-[14px] text-[#667085]">{label}</span>
        <span className="text-[18px] font-medium leading-[1.44] text-[#262626]">{value}</span>
      </div>
    </div>
  );
}

function KeyValueRow({
  label,
  value,
  valueClass,
  bold,
}: {
  label: string;
  value: string;
  valueClass?: string;
  bold?: boolean;
}) {
  return (
    <div className="flex min-h-[50px] items-center justify-between gap-4 border-b border-[#D9E2EC] last:border-b-0">
      <span className={cn("text-[14px] text-[#667085]", bold && "font-bold text-[#262626]")}>
        {label}
      </span>
      <span
        className={cn(
          "text-[18px] font-medium text-[#262626]",
          bold && "font-bold",
          valueClass
        )}
      >
        {value}
      </span>
    </div>
  );
}

function PaymentOption({
  selected,
  title,
  desc,
  active,
  onSelect,
}: {
  selected: boolean;
  title: string;
  desc: string;
  active?: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      onClick={onSelect}
      className={cn(
        "flex w-full items-start justify-between gap-3 rounded-2xl border p-5 text-start transition-colors",
        selected ? "border-[#0151C4] bg-[#E6EEF9]" : "border-[#D9E2EC] bg-[#F7FAFC]"
      )}
    >
      <span className="flex items-start gap-3">
        <span
          className={cn(
            "flex size-6 shrink-0 items-center justify-center rounded-full",
            selected ? "bg-[#B0C9ED]" : "bg-[#DEDEDE]"
          )}
        >
          {selected && <span className="size-3 rounded-full bg-[#0151C4]" />}
        </span>
        <span className="flex flex-col gap-2.5">
          <span className="text-[18px] font-bold leading-[1.44] text-[#262626]">{title}</span>
          <span className="text-[14px] text-[#667085]">{desc}</span>
        </span>
      </span>
      {active && (
        <span className="inline-flex h-7 items-center gap-1 rounded-lg bg-[#EDFAED] px-2 text-[12px] font-medium text-[#47CA4C]">
          نشط
          <span className="size-1.5 rounded-full bg-[#47CA4C]" />
        </span>
      )}
    </button>
  );
}

export function BookingFlow() {
  const router = useRouter();
  const [draft, setDraft] = useState<BookingDraft | null>(null);
  const [ready, setReady] = useState(false);
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [notes, setNotes] = useState("");
  const [payment, setPayment] = useState<"insurance" | "full">("full");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [bookingRef, setBookingRef] = useState("");
  const [insurance, setInsurance] = useState<Insurance | null>(null);
  const HAS_ACTIVE_INSURANCE = insurance !== null;
  const INSURANCE_COVERAGE = (insurance?.coverage_percentage ?? 0) / 100;

  useEffect(() => {
    insuranceRequest()
      .then((i) => setInsurance(i && isUsable(i) ? i : null))
      .catch(() => setInsurance(null));
  }, []);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    const d = readDraft();
    if (!d) {
      router.replace("/doctors");
      return;
    }
    setDraft(d);
    setReady(true);
  }, [router]);

  if (!ready || !draft) return null;

  const dateText = formatDayLabel(draft.date);
  const timeText = formatTime(draft.time);

  const covered = payment === "insurance" ? Math.round(draft.price * INSURANCE_COVERAGE) : 0;
  const toPay = draft.price - covered;

  const confirm = async () => {
  setError("");
  setLoading(true);
  try {
    const res = await apiPost<{ data: { booking_reference: string } }>(
      "/appointments/book",
      {
        doctor_id: String(draft.doctorId),
        appointment_date: draft.date,
        appointment_time: to24h(draft.time),
        notes: notes.trim(),
      }
    );
    setBookingRef(res.data.booking_reference);
    try {
      sessionStorage.removeItem("bookingDraft");
    } catch {}
    setStep(3);
  } catch (err) {
    setError(err instanceof Error ? err.message : "تعذر إتمام الحجز، حاول مرة أخرى");
  } finally {
    setLoading(false);
  }
};

  return (
    <div className="mx-auto flex w-full max-w-[710px] flex-col gap-9 px-4 py-10">
      <BookingStepper current={step} />

      {step === 1 && (
        <section className="flex flex-col gap-[30px]">
          <h1 className="text-[24px] font-bold leading-[1.36] text-[#262626]">تفاصيل الحجز</h1>

          <div className={cn(card, "flex flex-col gap-5")}>
            <DoctorHeader d={draft} />
            <div className="flex flex-col gap-3">
              <IconRow icon={CalendarPlus} label="التاريخ" value={dateText} />
              <IconRow icon={Clock} label="الوقت" value={timeText} />
              <IconRow icon={MapPin} label="العيادة" value={draft.clinic} />
            </div>
          </div>

          <div className={cn(card, "flex flex-col gap-6 p-4")}>
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-[20px] font-bold leading-[1.36] text-[#262626] sm:text-[24px]">
                هل تريد إضافة ملاحظة للطبيب؟
              </h2>
              <span className="shrink-0 rounded-lg bg-[#E9E9E9] px-2 py-2 text-[14px] font-medium text-[#667085]">
                اختياري
              </span>
            </div>
            <div className="flex flex-col gap-4">
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                maxLength={500}
                rows={4}
                placeholder="اكتب أى معلومات تود مشاركتها مع الطبيب قبل الموعد ........"
                className="h-[132px] w-full resize-none rounded-lg border border-[#D9E2EC] p-4 text-[16px] text-[#262626] outline-none placeholder:text-[#949494] focus-visible:ring-2 focus-visible:ring-[#0151C4]"
              />
              <p className="text-[16px] text-[#949494]">
                لا تُشارك معلومات شخصية حساسة في هذه الخانة.
              </p>
            </div>
          </div>

          <div className="flex flex-col items-center gap-4 px-4">
            <Button type="button" className={primaryBtn} onClick={() => setStep(2)}>
              متابعة
            </Button>
            <Link href={`/doctors/${draft.doctorId}`} className={linkBtn}>
              العودة وتغيير الموعد
            </Link>
          </div>
        </section>
      )}

      {step === 2 && (
        <section className="flex flex-col gap-[30px]">
          <h1 className="text-[24px] font-bold leading-[1.36] text-[#262626]">راجع تفاصيل موعدك</h1>

          <div className="flex flex-col gap-4">
            <div className={cn(card, "flex flex-col gap-5")}>
              <DoctorHeader d={draft} />
              <div className="flex flex-col">
                <KeyValueRow label="التاريخ" value={dateText} />
                <KeyValueRow label="الوقت" value={timeText} />
                <KeyValueRow label="العيادة" value={draft.clinic} />
              </div>
            </div>

            <div className={cn(card, "flex flex-col gap-6 p-4")}>
              <h2 className="text-[24px] font-bold leading-[1.36] text-[#262626]">طريقة الدفع</h2>
              <div role="radiogroup" aria-label="طريقة الدفع" className="flex flex-col gap-4">
                {HAS_ACTIVE_INSURANCE && (
                  <PaymentOption
                    selected={payment === "insurance"}
                    active
                    title="التأمين الطبي"
                    desc={insurance?.coverage_percentage != null ? `${insurance.insurance_company}، تغطية تقديرية ${insurance.coverage_percentage}٪ وتتأكد في العيادة` : `${insurance?.insurance_company}، التغطية تتحدد في العيادة`}
                    onSelect={() => setPayment("insurance")}
                  />
                )}
                <PaymentOption
                  selected={payment === "full"}
                  title="الدفع الكامل"
                  desc="بدون استخدام التأمين الطبي"
                  onSelect={() => setPayment("full")}
                />
              </div>
            </div>

            <div className={cn(card, "flex flex-col gap-6")}>
              <h2 className="text-[24px] font-bold leading-[1.36] text-[#262626]">ملخص الدفع</h2>
              <div className="flex flex-col gap-8">
                <div className="flex flex-col">
                  <KeyValueRow label="سعر الكشف" value={`${draft.price} ج.م`} />
                  {payment === "insurance" && covered > 0 && (
                    <KeyValueRow
                      label={`تغطية التأمين (${Math.round(INSURANCE_COVERAGE * 100)}٪)`}
                      value={`-${covered} ج.م`}
                      valueClass="text-[#40B644]"
                    />
                  )}
                  <KeyValueRow label="المطلوب دفعه" value={`${toPay} ج.م`} bold />
                </div>

                {error && (
                  <p role="alert" className="text-[14px] font-medium text-red-600">
                    {error}
                  </p>
                )}

                <div className="flex flex-col items-center gap-4">
                  <Button type="button" disabled={loading} className={primaryBtn} onClick={confirm}>
                    {loading ? "جارٍ تأكيد الحجز..." : "تأكيد الحجز"}
                  </Button>
                  <button type="button" className={linkBtn} onClick={() => setStep(1)}>
                    تعديل الموعد
                  </button>
                </div>
              </div>
            </div>
          </div>
        </section>
      )}

      {step === 3 && (
        <section className="flex flex-col gap-[30px]">
          <div className="flex flex-col items-center gap-2 text-center">
            <span className="mb-2 flex size-[72px] items-center justify-center rounded-full bg-[#E3F6E4]">
              <Check className="size-10 text-[#47CA4C]" strokeWidth={2.5} />
            </span>
            <h1 className="text-[24px] font-bold leading-[1.36] text-[#262626]">
              تم حجز موعدك بنجاح 🎉
            </h1>
            <p className="text-[16px] text-[#667085]">موعدك مع {draft.doctorName} مؤكّد.</p>
          </div>

          <div className={cn(card, "flex flex-col gap-5")}>
            <DoctorHeader d={draft} />
            <div className="flex flex-col">
              <KeyValueRow label="التاريخ" value={dateText} />
              <KeyValueRow label="الوقت" value={timeText} />
              <KeyValueRow label="العيادة" value={draft.clinic} />
              <KeyValueRow label="سعر الاستشارة" value={`${draft.price} جنيه`} />
              <KeyValueRow label="رقم الحجز" value={bookingRef} />
            </div>
          </div>

          <div className="flex items-center gap-3 rounded-2xl bg-[#E6EEF9] p-4 text-[14px] text-[#262626]">
            <Info className="size-5 shrink-0 text-[#0151C4]" />
            <p>سيصلك تذكير بالموعد قبل يوم. تأكد من الوصول قبل 10 دقائق من وقت الموعد.</p>
          </div>

          <div className="flex flex-col items-center gap-4 px-4">
            <Link
              href="/appointments"
              className={cn(
                primaryBtn,
                "inline-flex items-center justify-center transition-colors"
              )}
            >
              عرض تفاصيل الموعد
            </Link>
            <Link href="/" className={linkBtn}>
              العودة للرئيسية
            </Link>
          </div>
        </section>
      )}
    </div>
  );
}
