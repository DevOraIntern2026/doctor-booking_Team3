"use client";

import { useEffect, useState, type ChangeEvent, type FormEvent, type ReactNode } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  type AdminSpeciality,
  type NewDoctorInput,
  createDoctor,
  getAdminSpecialities,
} from "@/lib/admin";

const DAYS = ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"];
const SLOT_OPTIONS = [15, 20, 30, 45, 60];

const field = "h-11 w-full rounded-lg border border-[#D9E2EC] bg-white px-3";
const area = "w-full resize-none rounded-lg border border-[#D9E2EC] bg-white p-3";

const ERRORS_AR: Record<string, string> = {
  "Email already registered": "البريد الإلكتروني مسجل بالفعل",
  "License number already registered": "رقم الترخيص مسجل بالفعل",
  "Speciality not found": "التخصص غير موجود",
};

const empty = {
  full_name: "",
  email: "",
  password: "",
  phone: "",
  speciality_id: "",
  title: "",
  license_number: "",
  years_of_experience: "",
  consultation_fee: "",
  bio: "",
  education_and_qualifications: "",
  languages: "",
  clinic_name: "",
  clinic_phone: "",
  governorate: "",
  area: "",
  clinic_address: "",
  start_time: "",
  end_time: "",
  break_start: "",
  break_end: "",
  slot_duration_minutes: "30",
};
type Form = typeof empty;

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-4 rounded-2xl border border-[#D9E2EC] bg-white p-5">
      <h2 className="text-[20px] font-bold text-[#262626]">{title}</h2>
      <div className="grid gap-4 sm:grid-cols-2">{children}</div>
    </section>
  );
}

function Field({
  label,
  required,
  wide,
  children,
}: {
  label: string;
  required?: boolean;
  wide?: boolean;
  children: ReactNode;
}) {
  return (
    <label className={`flex flex-col gap-2 text-[15px] font-medium text-[#262626] ${wide ? "sm:col-span-2" : ""}`}>
      <span>
        {label}
        {required ? (
          <span className="text-red-600"> *</span>
        ) : (
          <span className="text-[13px] font-normal text-[#667085]"> (اختياري)</span>
        )}
      </span>
      {children}
    </label>
  );
}

const str = (v: string) => v.trim() || undefined;
const num = (v: string) => (v.trim() === "" ? undefined : Number(v));

/** نفس قواعد الـ Backend، عشان ما نعملش حساب مستخدم ويفشل الدكتور بعده */
function validate(f: Form, days: number[]): string {
  if (!f.full_name.trim()) return "اسم الطبيب مطلوب";
  if (!f.email.trim()) return "البريد الإلكتروني مطلوب";
  if (f.password.length < 8) return "كلمة المرور يجب ألا تقل عن 8 أحرف";
  if (!f.speciality_id) return "اختر التخصص";
  const fee = num(f.consultation_fee);
  if (fee === undefined || Number.isNaN(fee) || fee < 0) return "أدخل سعر الكشف";
  if (days.length > 0) {
    if (!f.start_time || !f.end_time) return "حدد وقت بداية ونهاية العمل";
    if (f.start_time >= f.end_time) return "وقت النهاية يجب أن يكون بعد وقت البداية";
    if (f.break_start || f.break_end) {
      if (!f.break_start || !f.break_end) return "حدد بداية ونهاية الاستراحة معًا";
      if (f.break_start >= f.break_end) return "نهاية الاستراحة يجب أن تكون بعد بدايتها";
      if (f.break_start < f.start_time || f.break_end > f.end_time)
        return "الاستراحة يجب أن تكون داخل ساعات العمل";
    }
  }
  return "";
}

function build(f: Form, days: number[]): NewDoctorInput {
  return {
    full_name: f.full_name.trim(),
    email: f.email.trim(),
    password: f.password,
    speciality_id: f.speciality_id,
    consultation_fee: Number(f.consultation_fee),
    phone: str(f.phone),
    title: str(f.title),
    license_number: str(f.license_number),
    years_of_experience: num(f.years_of_experience),
    bio: str(f.bio),
    education_and_qualifications: str(f.education_and_qualifications),
    languages: f.languages.split(/[,،]/).map((s) => s.trim()).filter(Boolean),
    clinic_name: str(f.clinic_name),
    clinic_phone: str(f.clinic_phone),
    governorate: str(f.governorate),
    area: str(f.area),
    clinic_address: str(f.clinic_address),
    slot_duration_minutes: Number(f.slot_duration_minutes),
    ...(days.length > 0
      ? {
          schedule: {
            working_days: days,
            start_time: f.start_time,
            end_time: f.end_time,
            break_start: str(f.break_start),
            break_end: str(f.break_end),
          },
        }
      : {}),
  };
}

export default function NewDoctorPage() {
  const router = useRouter();
  const [form, setForm] = useState<Form>(empty);
  const [days, setDays] = useState<number[]>([]);
  const [specialities, setSpecialities] = useState<AdminSpeciality[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getAdminSpecialities()
      .then((list) => setSpecialities(list.filter((s) => s.active_status !== false)))
      .catch(() => setError("تعذر تحميل التخصصات"));
  }, []);

  const set =
    (key: keyof Form) =>
    (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }));

  const toggleDay = (d: number) =>
    setDays((cur) => (cur.includes(d) ? cur.filter((x) => x !== d) : [...cur, d].sort()));

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const problem = validate(form, days);
    if (problem) {
      setError(problem);
      return;
    }
    setError("");
    setLoading(true);
    try {
      await createDoctor(build(form, days));
      router.push("/admin/doctors?status=pending");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      setError(ERRORS_AR[msg] ?? (msg || "تعذر إضافة الطبيب، حاول مرة أخرى"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={submit} className="mx-auto flex max-w-[1020px] flex-col gap-5">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-[24px] font-bold text-[#262626]">إضافة طبيب</h1>
        <Link href="/admin/doctors" className="text-[15px] text-[#667085] hover:text-[#262626]">
          العودة للأطباء
        </Link>
      </div>

      <Section title="البيانات الأساسية">
        <Field label="الاسم الكامل" required>
          <input value={form.full_name} onChange={set("full_name")} className={field} />
        </Field>
        <Field label="البريد الإلكتروني" required>
          <input type="email" dir="ltr" value={form.email} onChange={set("email")} className={field} />
        </Field>
        <Field label="كلمة المرور" required>
          <input type="password" dir="ltr" value={form.password} onChange={set("password")} className={field} />
        </Field>
        <Field label="رقم الهاتف">
          <input type="tel" dir="ltr" value={form.phone} onChange={set("phone")} className={field} />
        </Field>
        <Field label="التخصص" required>
          <select value={form.speciality_id} onChange={set("speciality_id")} className={field}>
            <option value="">اختر التخصص</option>
            {specialities.map((s) => (
              <option key={s._id} value={s._id}>
                {s.name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="اللقب">
          <input value={form.title} onChange={set("title")} placeholder="مثال: استشاري" className={field} />
        </Field>
      </Section>

      <Section title="المعلومات المهنية">
        <Field label="سعر الكشف (جنيه)" required>
          <input type="number" min={0} value={form.consultation_fee} onChange={set("consultation_fee")} className={field} />
        </Field>
        <Field label="سنوات الخبرة">
          <input type="number" min={0} value={form.years_of_experience} onChange={set("years_of_experience")} className={field} />
        </Field>
        <Field label="رقم الترخيص">
          <input dir="ltr" value={form.license_number} onChange={set("license_number")} className={field} />
        </Field>
        <Field label="اللغات">
          <input value={form.languages} onChange={set("languages")} placeholder="العربية، الإنجليزية" className={field} />
        </Field>
        <Field label="نبذة" wide>
          <textarea rows={3} value={form.bio} onChange={set("bio")} className={area} />
        </Field>
        <Field label="التعليم والمؤهلات" wide>
          <textarea rows={3} value={form.education_and_qualifications} onChange={set("education_and_qualifications")} className={area} />
        </Field>
      </Section>

      <Section title="العيادة">
        <Field label="اسم العيادة">
          <input value={form.clinic_name} onChange={set("clinic_name")} className={field} />
        </Field>
        <Field label="هاتف العيادة">
          <input type="tel" dir="ltr" value={form.clinic_phone} onChange={set("clinic_phone")} className={field} />
        </Field>
        <Field label="المحافظة">
          <input value={form.governorate} onChange={set("governorate")} className={field} />
        </Field>
        <Field label="المنطقة">
          <input value={form.area} onChange={set("area")} className={field} />
        </Field>
        <Field label="عنوان العيادة" wide>
          <input value={form.clinic_address} onChange={set("clinic_address")} className={field} />
        </Field>
      </Section>

      <Section title="جدول العمل">
        <div className="sm:col-span-2">
          <p className="mb-2 text-[15px] font-medium text-[#262626]">
            أيام العمل <span className="text-[13px] font-normal text-[#667085]">(اختياري)</span>
          </p>
          <div className="flex flex-wrap gap-2">
            {DAYS.map((name, i) => {
              const on = days.includes(i);
              return (
                <button
                  key={name}
                  type="button"
                  aria-pressed={on}
                  onClick={() => toggleDay(i)}
                  className={`h-10 rounded-lg border px-4 text-[14px] ${
                    on
                      ? "border-[#2E9A93] bg-[#E1F6F4] font-bold text-[#2E9A93]"
                      : "border-[#D9E2EC] text-[#667085] hover:bg-[#F7FAFC]"
                  }`}
                >
                  {name}
                </button>
              );
            })}
          </div>
        </div>

        {days.length > 0 && (
          <>
            <Field label="بداية العمل" required>
              <input type="time" dir="ltr" value={form.start_time} onChange={set("start_time")} className={field} />
            </Field>
            <Field label="نهاية العمل" required>
              <input type="time" dir="ltr" value={form.end_time} onChange={set("end_time")} className={field} />
            </Field>
            <Field label="بداية الاستراحة">
              <input type="time" dir="ltr" value={form.break_start} onChange={set("break_start")} className={field} />
            </Field>
            <Field label="نهاية الاستراحة">
              <input type="time" dir="ltr" value={form.break_end} onChange={set("break_end")} className={field} />
            </Field>
          </>
        )}

        <Field label="مدة الموعد الواحد">
          <select value={form.slot_duration_minutes} onChange={set("slot_duration_minutes")} className={field}>
            {SLOT_OPTIONS.map((m) => (
              <option key={m} value={m}>
                {m} دقيقة
              </option>
            ))}
          </select>
        </Field>
      </Section>

      {error && (
        <p role="alert" className="text-[15px] font-medium text-red-600">
          {error}
        </p>
      )}

      <div className="flex gap-3">
        <button
          type="submit"
          disabled={loading}
          className="h-12 rounded-lg bg-[#2E9A93] px-8 text-[16px] font-medium text-white hover:bg-[#278780] disabled:opacity-60"
        >
          {loading ? "جارٍ الحفظ..." : "إضافة الطبيب"}
        </button>
        <Link
          href="/admin/doctors"
          className="flex h-12 items-center rounded-lg border border-[#D9E2EC] bg-white px-8 text-[16px] text-[#667085] hover:bg-[#F7FAFC]"
        >
          إلغاء
        </Link>
      </div>
    </form>
  );
}
