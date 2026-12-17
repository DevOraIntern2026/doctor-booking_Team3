"use client";

import * as React from "react";
import { Eye, EyeOff, Lock, Mail } from "lucide-react";

import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
  Field,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldSeparator,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiPost, saveToken } from "@/lib/api";

const LOGIN_PATH = "/auth/login";

const inputClass =
  "h-[52px] rounded-xl border border-[#D9E2EC] bg-white ps-12 pe-4 text-sm text-[#262626] placeholder:text-[#949494] shadow-[1px_2px_10px_rgba(1,31,70,0.04)]";

const labelClass = "text-lg font-medium text-[#262626]";

export function LoginForm({
  className,
  ...props
}: React.ComponentProps<"form">) {
  const router = useRouter();
  const [showPassword, setShowPassword] = React.useState(false);
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [error, setError] = React.useState("");
  const [loading, setLoading] = React.useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiPost<{
        data: {
          token: string;
          user: { full_name: string; role: string };
        };
      }>(LOGIN_PATH, { email, password });

      saveToken(res.data.token);
      try {
        localStorage.setItem("user", JSON.stringify(res.data.user));
      } catch {}

      router.push("/doctors");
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
  }

  return (
    <form
      dir="rtl"
      onSubmit={handleSubmit}
      className={cn("flex w-full max-w-[490px] flex-col gap-5 font-cairo", className)}
      {...props}
    >
      <div className="flex flex-col gap-1.5 text-right">
        <h1 className="text-2xl font-bold leading-tight text-[#262626]">
          أهلًا بعودتك إلى نبضة
        </h1>
        <p className="text-sm font-medium text-[#667085]">
          سجّل دخولك للوصول إلى مواعيدك ومتابعة رحلتك الصحية.
        </p>
      </div>

      <FieldGroup className="gap-3.5">

        <Field>
          <FieldLabel htmlFor="email" className={cn(labelClass, "text-sm mb-1 font-medium")}>
            البريد الإلكتروني
          </FieldLabel>
          <div className="relative">
            <Mail className="pointer-events-none absolute start-3.5 top-1/2 size-4.5 -translate-y-1/2 text-[#949494]" />
            <Input
              id="email"
              type="email"
              placeholder="أدخل بريدك الإلكتروني"
              required
              className={cn(inputClass, "h-11 text-sm ps-10")}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
        </Field>

        <Field>
          <FieldLabel htmlFor="password" className={cn(labelClass, "text-sm mb-1 font-medium")}>
            كلمة المرور
          </FieldLabel>
          <div className="relative">
            <Lock className="pointer-events-none absolute start-3.5 top-1/2 size-4.5 -translate-y-1/2 text-[#949494]" />
            <Input
              id="password"
              type={showPassword ? "text" : "password"}
              placeholder="أدخل كلمة المرور"
              required
              className={cn(inputClass, "h-11 text-sm ps-10 pe-10")}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? "إخفاء كلمة المرور" : "إظهار كلمة المرور"}
              className="absolute end-3.5 top-1/2 -translate-y-1/2 text-[#667085]"
            >
              {showPassword ? <Eye className="size-4.5" /> : <EyeOff className="size-4.5" />}
            </button>
          </div>
          <div className="mt-1 flex justify-start">
            <Link
              href="/forgot-password"
              className="text-xs font-medium text-[#0151C4] underline-offset-4 hover:underline"
            >
              نسيت كلمة المرور؟
            </Link>
          </div>
        </Field>

        {error && (
          <p className="text-sm font-medium text-red-600">{error}</p>
        )}

        <Field className="mt-1">
          <Button
            type="submit"
            disabled={loading}
            className="h-11 w-full rounded-xl bg-[#0151C4] text-sm font-medium text-white hover:bg-[#0151C4]/90"
          >
            {loading ? "جارٍ تسجيل الدخول..." : "تسجيل الدخول"}
          </Button>
        </Field>

        <FieldSeparator className="my-1 text-sm font-medium text-[#6F6F6F]">
          أو
        </FieldSeparator>

        <Field className="gap-2.5">
          <Button
            variant="outline"
            type="button"
            className="h-11 w-full gap-2.5 rounded-xl border-[#D9E2EC] bg-[#F7FAFC] text-sm text-[#262626]"
          >
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" className="size-5">
              <path fill="#4285F4" d="M23.49 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z" />
              <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24z" />
              <path fill="#FBBC05" d="M5.27 14.29c-.25-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62H1.29A11.86 11.86 0 0 0 0 12c0 1.94.46 3.77 1.29 5.38l3.98-3.09z" />
              <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.98 3.09C6.22 6.86 8.87 4.75 12 4.75z" />
            </svg>
            المتابعة باستخدام Google
          </Button>

          <FieldDescription className="flex items-center justify-center gap-1 text-sm font-medium text-[#667085]">
            ليس لديك حساب؟
            <Link
              href="/register"
              className="text-xs font-medium text-[#0151C4] underline-offset-4 hover:underline"
            >
              إنشاء حساب
            </Link>
          </FieldDescription>
        </Field>
      </FieldGroup>
    </form>
  );
}