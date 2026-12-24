"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getToken } from "@/lib/api";
import { Insurance, expiryParts, insuranceRequest, isUsable } from "@/lib/insurance";

const empty = { insurance_company: "", birth_date: "", card_number: "", expiry_date: "" };
const input =
  "h-11 w-full rounded-lg border border-[#D9E2EC] bg-[#F7FAFC] px-3 text-[14px] text-[#262626] outline-none focus-visible:ring-2 focus-visible:ring-[#0151C4]";
const primary = "flex h-11 flex-1 items-center justify-center rounded-lg bg-[#0151C4] text-white disabled:opacity-50";
const secondary = "flex h-11 w-40 items-center justify-center rounded-lg border border-[#667085] text-[#667085]";

const expiryText = (date: string) => {
  const { month, year } = expiryParts(date);
  return `${String(month).padStart(2, "0")}/${String(year % 100).padStart(2, "0")}`;
};

export default function InsurancePage() {
  const router = useRouter();
  const [saved, setSaved] = useState<Insurance | null>(null);
  const [form, setForm] = useState(empty);
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [loadFailed, setLoadFailed] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    insuranceRequest()
      .then(setSaved)
      .catch(() => setLoadFailed(true))
      .finally(() => setLoading(false));
  }, [router]);

  const startEdit = () => {
    if (!saved) return;
    setForm({
      insurance_company: saved.insurance_company,
      birth_date: saved.birth_date?.slice(0, 10) ?? "",
      card_number: "",
      expiry_date: expiryText(saved.expiry_date),
    });
    setError("");
    setEditing(true);
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const number = form.card_number.replace(/\s/g, "");
    if ((!saved || number) && !/^\d{13,19}$/.test(number)) {
      setError("رقم البطاقة لازم يكون من 13 إلى 19 رقم");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const result = await insuranceRequest(saved ? "PUT" : "POST", {
        insurance_company: form.insurance_company.trim(),
        expiry_date: form.expiry_date,
        ...(form.birth_date ? { birth_date: form.birth_date } : {}),
        ...(number ? { card_number: number, card_last4: number.slice(-4) } : {}),
      });
      setSaved(result);
      setForm(empty);
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر حفظ التأمين");
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!window.confirm("هل تريد حذف التأمين الطبي؟")) return;
    setError("");
    try {
      await insuranceRequest("DELETE");
      setSaved(null);
      setForm(empty);
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر حذف التأمين");
    }
  };

  const showForm = !saved || editing;

  return (
    <main dir="rtl" className="min-h-screen bg-[#F7FAFC] font-cairo">
      <div className="mx-auto flex w-full max-w-[830px] flex-col gap-5 px-4 py-8">
        <h1 className="text-[24px] font-bold text-[#262626]">
          {showForm ? (saved ? "تعديل التأمين الطبي" : "إضافة التأمين الطبي") : "تأميني الطبي"}
        </h1>
        {error && <p role="alert" className="text-red-600">{error}</p>}

        {loading ? (
          <p className="text-[#667085]">جارٍ التحميل...</p>
        ) : loadFailed ? (
          <p role="alert" className="text-red-600">تعذر تحميل بيانات التأمين، حدّث الصفحة أو سجّل الدخول من جديد.</p>
        ) : showForm ? (
          <form onSubmit={submit} className="flex flex-col gap-4 rounded-2xl border border-[#D9E2EC] bg-white p-5">
            <label>شركة التأمين
              <input className={input} required minLength={2} maxLength={100} placeholder="اكتب اسم شركة التأمين"
                value={form.insurance_company} onChange={(e) => setForm({ ...form, insurance_company: e.target.value })} />
            </label>
            <label>تاريخ الميلاد
              <input className={input} type="date" value={form.birth_date}
                onChange={(e) => setForm({ ...form, birth_date: e.target.value })} />
            </label>
            <label>رقم بطاقة التأمين
              <input className={input} inputMode="numeric" required={!saved} autoComplete="off" dir="ltr"
                placeholder={saved ? `اتركه فارغًا للاحتفاظ بالرقم المنتهي بـ ${saved.card_last4}` : "أدخل رقم بطاقة التأمين"}
                value={form.card_number} onChange={(e) => setForm({ ...form, card_number: e.target.value })} />
            </label>
            <label>تاريخ انتهاء التأمين
              <input className={input} required pattern="(0[1-9]|1[0-2])/[0-9]{2}" title="شهر/سنة مثل 08/28"
                placeholder="MM/YY" dir="ltr" maxLength={5} value={form.expiry_date}
                onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} />
            </label>
            <div className="flex gap-3 pt-3">
              <button type="submit" disabled={busy} className={primary}>
                {busy ? "جارٍ الحفظ..." : saved ? "حفظ التعديلات" : "إضافة التأمين الطبي"}
              </button>
              {saved ? (
                <button type="button" className={secondary} onClick={() => setEditing(false)}>إلغاء</button>
              ) : (
                <Link href="/doctors" className={secondary}>تخطى</Link>
              )}
            </div>
          </form>
        ) : (
          saved && (
            <div className="flex flex-col gap-3 rounded-2xl border border-[#D9E2EC] bg-white p-5 text-[#262626]">
              <p className="text-[20px] font-bold">{saved.insurance_company}</p>
              <p>رقم البطاقة: <bdi dir="ltr">**** {saved.card_last4}</bdi></p>
              <p>تاريخ الانتهاء: <bdi dir="ltr">{expiryText(saved.expiry_date)}</bdi></p>
              <p className={isUsable(saved) ? "text-[#2E8B32]" : "text-red-600"}>
                {isUsable(saved) ? "نشط" : "غير نشط أو منتهي"}
              </p>
              <div className="flex gap-3 pt-3">
                <button type="button" className={primary} onClick={startEdit}>تعديل</button>
                <button type="button" className={`${secondary} text-red-600`} onClick={remove}>حذف</button>
              </div>
            </div>
          )
        )}
      </div>
    </main>
  );
}
