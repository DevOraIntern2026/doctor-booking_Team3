"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, Lock, Mail } from "lucide-react";
import { apiPost } from "@/lib/api";

const input =
  "h-[52px] w-full rounded-xl border border-[#D9E2EC] bg-white px-12 text-[14px] text-[#262626] placeholder:text-[#949494] outline-none focus-visible:ring-2 focus-visible:ring-[#39C0B8]";
const label = "text-[18px] font-medium text-[#262626]";
const icon = "pointer-events-none absolute start-4 top-1/2 size-5 -translate-y-1/2 text-[#667085]";

export function AdminLoginForm() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiPost<{ data: { token: string; user: { role: string; full_name: string } } }>(
        "/auth/login",
        { email, password }
      );
      if (res.data.user.role !== "admin") {
        setError("الحساب ده مش حساب مسؤول");
        return;
      }
      // مفتاح منفصل عن المريض عشان جلسة الأدمن ما تظهرش في موقع المرضى
      localStorage.setItem("adminToken", res.data.token);
      localStorage.setItem("adminName", res.data.user.full_name);
      router.push("/admin/dashboard");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      setError(
        msg.includes("Invalid email or password")
          ? "البريد الإلكتروني أو كلمة المرور غير صحيحة"
          : msg || "حدث خطأ، حاول مرة أخرى"
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={submit} className="flex w-full flex-col gap-5">
      <div className="mb-3 flex flex-col gap-2">
        <h1 className="text-[26px] font-bold text-[#262626]">أهلًا بعودتك إلى نبضة</h1>
        <p className="text-[16px] font-medium text-[#667085]">سجّل الدخول للوصول إلى لوحة تحكم نبضة.</p>
      </div>

      <label className="flex flex-col gap-2">
        <span className={label}>البريد الإلكتروني</span>
        <span className="relative">
          <Mail className={icon} />
          <input type="email" required autoComplete="email" placeholder="أدخل بريدك الإلكتروني"
            className={input} value={email} onChange={(e) => setEmail(e.target.value)} />
        </span>
      </label>

      <div className="flex flex-col gap-2">
        <label htmlFor="admin-password" className={label}>كلمة المرور</label>
        <div className="relative">
          <Lock className={icon} />
          <input id="admin-password" type={show ? "text" : "password"} required
            autoComplete="current-password" placeholder="أدخل كلمة المرور"
            className={input} value={password} onChange={(e) => setPassword(e.target.value)} />
          <button type="button" onClick={() => setShow(!show)}
            aria-label={show ? "إخفاء كلمة المرور" : "إظهار كلمة المرور"}
            className="absolute end-4 top-1/2 -translate-y-1/2 text-[#667085]">
            {show ? <Eye className="size-5" /> : <EyeOff className="size-5" />}
          </button>
        </div>
      </div>

      <Link href="/admin/forgot-password" className="text-[18px] font-medium text-[#2E9A93] hover:underline">
        نسيت كلمة المرور؟
      </Link>

      {error && <p role="alert" className="text-[14px] font-medium text-red-600">{error}</p>}

      <button type="submit" disabled={loading}
        className="h-[52px] w-full rounded-xl bg-[#39C0B8] text-[16px] font-medium text-[#262626] disabled:opacity-50">
        {loading ? "جارٍ الدخول..." : "الدخول كمسؤول"}
      </button>
    </form>
  );
}
