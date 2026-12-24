"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Camera, User } from "lucide-react";
import { getToken } from "@/lib/api";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  "https://vercel-hospital-management-system.vercel.app/api";

type Profile = {
  full_name: string;
  email: string;
  phone: string | null;
  gender: string | null;
  governorate: string | null;
  avatar: string | null;
};

const card = "rounded-2xl border border-[#D9E2EC] bg-white p-5";
const input =
  "h-11 w-full rounded-lg border border-[#D9E2EC] bg-[#F7FAFC] px-3 text-[14px] text-[#262626] outline-none focus-visible:ring-2 focus-visible:ring-[#0151C4] read-only:text-[#667085]";
const save = "h-11 flex-1 rounded-lg bg-[#0151C4] text-white disabled:opacity-50";
const cancel = "h-11 w-32 rounded-lg border border-[#667085] text-[#667085]";

export default function ProfilePage() {
  const router = useRouter();
  const [saved, setSaved] = useState<Profile | null>(null);
  const [form, setForm] = useState<Profile | null>(null);
  const [passwords, setPasswords] = useState({ current_password: "", new_password: "" });
  const [message, setMessage] = useState({ text: "", ok: false });
  const [busy, setBusy] = useState(false);

  const logout = useCallback(() => {
    try {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
    } catch {}
    router.replace("/login");
  }, [router]);

  const request = useCallback(
    async (path: string, method = "GET", body?: object | FormData) => {
      const isFile = body instanceof FormData;
      const res = await fetch(`${BASE_URL}/user${path}`, {
        method,
        cache: "no-store",
        headers: {
          Authorization: `Bearer ${getToken()}`,
          ...(body && !isFile ? { "Content-Type": "application/json" } : {}),
        },
        body: isFile ? body : body ? JSON.stringify(body) : undefined,
      });
      const data = await res.json().catch(() => ({}));
      if (res.status === 401) logout();
      if (!res.ok) throw new Error(data?.message ?? `Request failed (${res.status})`);
      return data;
    },
    [logout]
  );

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    request("/get-profile")
      .then((res) => {
        setSaved(res.data);
        setForm(res.data);
      })
      .catch(() => setMessage({ text: "تعذر تحميل بياناتك", ok: false }));
  }, [request, router]);

  const run = async (task: () => Promise<void>) => {
    setBusy(true);
    setMessage({ text: "", ok: false });
    try {
      await task();
    } catch (err) {
      setMessage({ text: err instanceof Error ? err.message : "حدث خطأ", ok: false });
    } finally {
      setBusy(false);
    }
  };

  const saveProfile = (e: FormEvent) => {
    e.preventDefault();
    if (!form) return;
    // الحقول الفاضية ما بتتبعتش لأن الـ Backend بيرفضها
    const body = Object.fromEntries(
      (["full_name", "phone", "gender", "governorate"] as const)
        .map((key) => [key, form[key]?.trim()])
        .filter(([, value]) => value)
    );
    run(async () => {
      const res = await request("/profile", "PUT", body);
      const next = { ...form, ...res.data, avatar: res.data.avatar ?? form.avatar };
      setSaved(next);
      setForm(next);
      setMessage({ text: "تم حفظ بياناتك", ok: true });
    });
  };

  const uploadAvatar = (file?: File) => {
    if (!file || !form) return;
    if (file.size > 2 * 1024 * 1024) {
      setMessage({ text: "حجم الصورة لازم يكون 2MB أو أقل", ok: false });
      return;
    }
    const body = new FormData();
    body.append("avatar", file);
    run(async () => {
      const res = await request("/avatar", "PUT", body);
      setForm({ ...form, avatar: res.data.avatar_url });
      setSaved((s) => s && { ...s, avatar: res.data.avatar_url });
      setMessage({ text: "تم تحديث الصورة", ok: true });
    });
  };

  const changePassword = (e: FormEvent) => {
    e.preventDefault();
    run(async () => {
      await request("/change-password", "POST", passwords);
      window.alert("تم تغيير كلمة المرور، سجّل الدخول من جديد");
      logout();
    });
  };

  return (
    <main dir="rtl" className="min-h-screen bg-[#F7FAFC] font-cairo">
      <div className="mx-auto flex w-full max-w-[830px] flex-col gap-5 px-4 py-8">
        <div>
          <h1 className="text-[24px] font-bold text-[#262626]">بياناتي</h1>
          <p className="text-[14px] text-[#667085]">إدارة بياناتك الشخصية وإعدادات حسابك.</p>
        </div>

        {message.text && (
          <p role="status" className={message.ok ? "text-[#2E8B32]" : "text-red-600"}>{message.text}</p>
        )}
        {!form && !message.text && <p className="text-[#667085]">جارٍ التحميل...</p>}

        {form && (
          <>
            <div className={`${card} flex flex-col gap-6 md:flex-row`}>
              <div className="flex flex-col items-center gap-3 md:w-32">
                <label className="relative cursor-pointer" aria-label="تغيير الصورة">
                  <span className="flex size-24 items-center justify-center overflow-hidden rounded-full bg-[#D9E5F6]">
                    {form.avatar ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={form.avatar} alt="" className="size-full object-cover" />
                    ) : (
                      <User className="size-12 text-[#0151C4]" />
                    )}
                  </span>
                  <span className="absolute bottom-0 right-0 rounded-full border bg-white p-1.5">
                    <Camera className="size-4 text-[#0151C4]" />
                  </span>
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="sr-only"
                    disabled={busy}
                    onChange={(e) => uploadAvatar(e.target.files?.[0])}
                  />
                </label>
                <p className="font-bold text-[#262626]">{saved?.full_name}</p>
              </div>

              <form onSubmit={saveProfile} className="flex flex-1 flex-col gap-4 md:border-r md:border-[#D9E2EC] md:pr-6">
                <h2 className="text-[20px] font-bold text-[#262626]">المعلومات الشخصية</h2>
                <label>الاسم بالكامل
                  <input className={input} required minLength={2} maxLength={50} value={form.full_name}
                    onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
                </label>
                <label>البريد الإلكتروني
                  <input className={input} type="email" readOnly value={form.email} />
                </label>
                <label>رقم الموبايل
                  <input className={input} type="tel" inputMode="numeric" pattern="01[0125][0-9]{8}"
                    title="رقم مصري من 11 رقم" placeholder="أدخل رقم الموبايل" value={form.phone ?? ""}
                    onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                </label>
                <label>النوع
                  <select className={input} value={form.gender ?? ""}
                    onChange={(e) => setForm({ ...form, gender: e.target.value })}>
                    <option value="" disabled>اختر النوع</option>
                    <option value="male">ذكر</option>
                    <option value="female">أنثى</option>
                  </select>
                </label>
                <label>المحافظة
                  <input className={input} maxLength={50} placeholder="المحافظة" value={form.governorate ?? ""}
                    onChange={(e) => setForm({ ...form, governorate: e.target.value })} />
                </label>
                <div className="flex gap-2">
                  <button type="submit" disabled={busy} className={save}>حفظ</button>
                  <button type="button" className={cancel} onClick={() => setForm(saved)}>إلغاء</button>
                </div>
              </form>
            </div>

            <form onSubmit={changePassword} className={`${card} flex flex-col gap-4`}>
              <h2 className="text-[20px] font-bold text-[#262626]">تغيير كلمة المرور</h2>
              <label>كلمة المرور
                <input className={input} type="password" required autoComplete="current-password"
                  placeholder="أدخل كلمة المرور القديمة" value={passwords.current_password}
                  onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })} />
              </label>
              <label>كلمة المرور الجديدة
                <input className={input} type="password" required minLength={8} maxLength={64}
                  autoComplete="new-password" placeholder="أدخل كلمة المرور الجديدة" value={passwords.new_password}
                  onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })} />
              </label>
              <div className="flex gap-2">
                <button type="submit" disabled={busy} className={save}>حفظ</button>
                <button type="button" className={cancel}
                  onClick={() => setPasswords({ current_password: "", new_password: "" })}>إلغاء</button>
              </div>
            </form>
          </>
        )}
      </div>
    </main>
  );
}
