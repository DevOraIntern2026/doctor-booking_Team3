"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowRight, Mail } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiPost } from "@/lib/api";

export function ForgotPasswordForm({ className, admin, ...props }: React.ComponentPropsWithoutRef<"form"> & { admin?: boolean }) {
    const router = useRouter();
    const [email, setEmail] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);
        try {
            await apiPost("/auth/forgot-password", { email });
            try {
                sessionStorage.setItem("resetEmail", email);
            } catch {}
            router.push(admin ? "/admin/verify" : "/varify");
        } catch (err) {
            const msg = err instanceof Error ? err.message : "";
            setError(msg || "حدث خطأ، حاول مرة أخرى");
        } finally {
            setLoading(false);
        }
    };

    return (
        <form
            dir="rtl"
            onSubmit={handleSubmit}
            className={cn("flex w-full max-w-[577px] flex-col gap-[36px] font-cairo", className)}
            {...props}
        >
            <div className="flex justify-start">
                <Link
                    href={admin ? "/admin/login" : "/login"}
                    className={cn("flex items-center gap-2 text-base font-medium text-[#0151C4] hover:underline", admin && "text-[#2E9A93]")}
                >
                    <ArrowRight className="size-5" />
                    <span>العودة إلى تسجيل الدخول</span>
                </Link>
            </div>

            <div className="flex flex-col gap-[10px] text-right">
                <h1 className="text-[26px] font-bold leading-[131%] text-[#262626]">
                    نسيت كلمة المرور؟
                </h1>
                <p className="text-[16px] font-medium leading-[150%] text-[#667085]">
                    أدخل البريد الإلكتروني المرتبط بحسابك، وهنبعتلك رمز تحقق لإعادة تعيين كلمة المرور.
                </p>
            </div>

            <div className="flex flex-col gap-[36px]">
                <div className="flex flex-col gap-2">
                    <label htmlFor="email" className="text-right text-[18px] font-medium leading-[144%] text-[#262626]">
                        البريد الإلكتروني
                    </label>
                    <div className="relative">
                        <Input
                            id="email"
                            type="email"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            placeholder="أدخل بريدك الإلكتروني"
                            required
                            className="h-[52px] w-full rounded-[12px] border-[#D9E2EC] bg-white pe-[44px] ps-[16px] text-[14px] font-medium text-[#262626] shadow-[1px_2px_10px_rgba(1,31,70,0.04)] placeholder:text-[#667085] focus-visible:ring-[#0151C4]"
                        />
                        <Mail className="pointer-events-none absolute end-4 top-1/2 size-5 -translate-y-1/2 text-[#262626]" />
                    </div>
                </div>

                {error && (
                    <p className="text-right text-[14px] font-medium text-red-600">{error}</p>
                )}

                <Button
                    type="submit"
                    disabled={loading}
                    className={cn("h-[52px] w-full rounded-[12px] bg-[#0151C4] text-[16px] font-medium text-white hover:bg-[#0151C4]/90", admin && "bg-[#39C0B8] text-[16px] font-medium text-[#262626] hover:bg-[#39C0B8]/90")}
                >
                    {loading ? "جارٍ الإرسال..." : "إرسال رمز التحقق"}
                </Button>
            </div>
        </form>
    );
}