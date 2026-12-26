"use client";

import { useState } from "react";
import Link from "next/link";
import { Lock, Eye, EyeOff, Check } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiPost } from "@/lib/api";

export function NewPasswordForm({ className, ...props }: React.ComponentPropsWithoutRef<"form">) {
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [done, setDone] = useState(false);

    const [passwords, setPasswords] = useState({
        newPassword: "",
        confirmPassword: "",
    });

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const { name, value } = e.target;
        setPasswords((prev) => ({ ...prev, [name]: value }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");

        if (passwords.newPassword !== passwords.confirmPassword) {
            setError("كلمات المرور غير متطابقة");
            return;
        }

        let email = "";
        try {
            email = sessionStorage.getItem("resetEmail") ?? "";
        } catch {}
        if (!email) {
            setError("انتهت الجلسة، يرجى البدء من جديد.");
            return;
        }

        setLoading(true);
        try {
            await apiPost("/auth/reset-password", {
                email,
                new_password: passwords.newPassword,
                confirm_password: passwords.confirmPassword,
            });
            try {
                sessionStorage.removeItem("resetEmail");
            } catch {}
            setDone(true);
        } catch (err) {
            const msg = err instanceof Error ? err.message : "";
            setError(
                msg.includes("verify your code")
                    ? "يرجى تأكيد رمز التحقق أولاً"
                    : msg.includes("do not match")
                      ? "كلمات المرور غير متطابقة"
                      : msg || "حدث خطأ، حاول مرة أخرى"
            );
        } finally {
            setLoading(false);
        }
    };

    if (done) {
        return (
            <div
                dir="rtl"
                className={cn(
                    "flex w-full max-w-[577px] flex-col items-center gap-[36px] text-center font-cairo",
                    className
                )}
            >
                <span className="flex size-[88px] items-center justify-center rounded-full bg-[#E3F6E4]">
                    <Check className="size-11 text-[#47CA4C]" strokeWidth={2.5} />
                </span>
                <div className="flex flex-col gap-[10px]">
                    <h1 className="text-[26px] font-bold leading-[131%] text-[#262626]">
                        تم تغيير كلمة المرور بنجاح
                    </h1>
                    <p className="text-[16px] font-medium leading-[150%] text-[#667085]">
                        يمكنك الآن تسجيل الدخول بكلمة المرور الجديدة.
                    </p>
                </div>
                <Link
                    href="/login"
                    className="flex h-[52px] w-full items-center justify-center rounded-[12px] bg-[#0151C4] text-[16px] font-medium text-white hover:bg-[#0151C4]/90"
                >
                    تسجيل الدخول
                </Link>
            </div>
        );
    }

    return (
        <form
            dir="rtl"
            onSubmit={handleSubmit}
            className={cn("flex w-full max-w-[577px] flex-col gap-[36px] font-cairo", className)}
            {...props}
        >
            <div className="flex flex-col gap-[10px] text-right">
                <h1 className="text-[26px] font-bold leading-[131%] text-[#262626]">
                    إنشاء كلمة مرور جديدة
                </h1>
                <p className="text-[16px] font-medium leading-[150%] text-[#667085]">
                    اختار كلمة مرور جديدة لحسابك.
                </p>
            </div>

            <div className="flex flex-col gap-[36px]">
                <div className="flex flex-col gap-[16px]">
                    <div className="flex flex-col gap-[8px]">
                        <label htmlFor="newPassword" className="text-right text-[18px] font-medium leading-[144%] text-[#262626]">
                            كلمة المرور الجديدة
                        </label>
                        <div className="relative">
                            <Input
                                id="newPassword"
                                name="newPassword"
                                type={showPassword ? "text" : "password"}
                                value={passwords.newPassword}
                                onChange={handleChange}
                                placeholder="أدخل كلمة المرور الجديدة"
                                required
                                minLength={8}
                                className="h-[52px] w-full rounded-[12px] border-[#D9E2EC] bg-white pe-[44px] ps-[44px] text-[14px] font-normal text-[#262626] shadow-[1px_2px_10px_rgba(1,31,70,0.04)] placeholder:text-[#949494] focus-visible:ring-[#0151C4]"
                            />
                            <Lock className="pointer-events-none absolute end-4 top-1/2 size-5 -translate-y-1/2 text-[#949494]" />
                            <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="absolute start-4 top-1/2 -translate-y-1/2 text-[#667085] hover:text-[#262626]"
                            >
                                {showPassword ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
                            </button>
                        </div>
                    </div>

                    <div className="flex flex-col gap-[8px]">
                        <label htmlFor="confirmPassword" className="text-right text-[18px] font-medium leading-[144%] text-[#262626]">
                            تأكيد كلمة المرور
                        </label>
                        <div className="relative">
                            <Input
                                id="confirmPassword"
                                name="confirmPassword"
                                type={showConfirmPassword ? "text" : "password"}
                                value={passwords.confirmPassword}
                                onChange={handleChange}
                                placeholder="أعد إدخال كلمة المرور الجديدة"
                                required
                                minLength={8}
                                className="h-[52px] w-full rounded-[12px] border-[#D9E2EC] bg-white pe-[44px] ps-[44px] text-[14px] font-normal text-[#262626] shadow-[1px_2px_10px_rgba(1,31,70,0.04)] placeholder:text-[#949494] focus-visible:ring-[#0151C4]"
                            />
                            <Lock className="pointer-events-none absolute end-4 top-1/2 size-5 -translate-y-1/2 text-[#949494]" />
                            <button
                                type="button"
                                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                                className="absolute start-4 top-1/2 -translate-y-1/2 text-[#667085] hover:text-[#262626]"
                            >
                                {showConfirmPassword ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
                            </button>
                        </div>
                    </div>
                </div>

                {error && (
                    <p className="text-right text-[14px] font-medium text-red-600">{error}</p>
                )}

                <Button
                    type="submit"
                    disabled={loading}
                    className="h-[52px] w-full rounded-[12px] bg-[#0151C4] text-[16px] font-medium text-white hover:bg-[#0151C4]/90"
                >
                    {loading ? "جارٍ الحفظ..." : "تغيير كلمة المرور"}
                </Button>
            </div>
        </form>
    );
}
