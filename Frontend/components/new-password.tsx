"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Lock, Eye, EyeOff } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiPost } from "@/lib/api";

export function NewPasswordForm({ className, admin, ...props }: React.ComponentPropsWithoutRef<"form"> & { admin?: boolean }) {
    const router = useRouter();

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

    if (done && admin) {
        return (
            <div role="alertdialog" aria-label="تم تغيير كلمة المرور" className="fixed inset-0 z-50 flex items-start justify-center bg-[#124E4A]/50 p-6 font-cairo">
                <div dir="rtl" className="flex w-full max-w-[616px] flex-col gap-3 rounded-2xl bg-[#EDFAED] p-4">
                    <div className="flex items-center gap-4">
                        <span className="flex size-[72px] shrink-0 items-center justify-center rounded-full bg-[#C8EFC9]">
                            <Check className="size-10 text-[#40B644]" />
                        </span>
                        <div>
                            <h1 className="text-[24px] font-bold text-[#262626]">تم تغيير كلمة المرور بنجاح!</h1>
                            <p className="text-[14px] text-[#667085]">تقدر دلوقتي تسجل دخولك باستخدام كلمة المرور الجديدة.</p>
                        </div>
                    </div>
                    <Button type="button" autoFocus onClick={() => router.push("/admin/login")} className="h-11 w-full rounded-[12px] bg-[#39C0B8] text-[#262626]">
                        تسجيل الدخول
                    </Button>
                </div>
            </div>
        );
    }

    if (done) {
        return (
            <div dir="rtl" className="flex w-full max-w-[577px] flex-col items-center gap-5 text-center font-cairo">
                <h1 className="text-[26px] font-bold text-[#262626]">تم تغيير كلمة المرور بنجاح</h1>
                <p className="text-[#667085]">تقدر دلوقتي تسجل الدخول بكلمة المرور الجديدة.</p>
                <Button type="button" onClick={() => router.push("/login")} className="h-[52px] w-full rounded-[12px] bg-[#0151C4] text-white">
                    تسجيل الدخول
                </Button>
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
                    className={cn("h-[52px] w-full rounded-[12px] bg-[#0151C4] text-[16px] font-medium text-white hover:bg-[#0151C4]/90", admin && "bg-[#39C0B8] text-[16px] font-medium text-[#262626] hover:bg-[#39C0B8]/90")}
                >
                    {loading ? "جارٍ الحفظ..." : admin ? "حفظ كلمة المرور" : "تغيير كلمة المرور"}
                </Button>
            </div>
        </form>
    );
}