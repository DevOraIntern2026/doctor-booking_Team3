"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
    InputOTP,
    InputOTPGroup,
    InputOTPSlot,
} from "@/components/ui/input-otp";
import { apiPost } from "@/lib/api";

function getResetEmail(): string {
    try {
        return sessionStorage.getItem("resetEmail") ?? "";
    } catch {
        return "";
    }
}

export function VerifyCodeForm({ className, admin, ...props }: React.ComponentPropsWithoutRef<"form"> & { admin?: boolean }) {
    const router = useRouter();
    const [otp, setOtp] = useState("");
    const [timer, setTimer] = useState(35);
    const [error, setError] = useState("");
    const [info, setInfo] = useState("");
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (timer > 0) {
            const interval = setInterval(() => setTimer((prev) => prev - 1), 1000);
            return () => clearInterval(interval);
        }
    }, [timer]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setInfo("");

        const email = getResetEmail();
        if (!email) {
            setError("انتهت الجلسة، يرجى البدء من جديد.");
            return;
        }
        if (otp.length !== 6) {
            setError("يرجى إدخال الرمز المكوّن من 6 أرقام.");
            return;
        }

        setLoading(true);
        try {
            await apiPost("/auth/verify-email", { email, otp });
            router.push(admin ? "/admin/new-password" : "/new-password");
        } catch (err) {
            const msg = err instanceof Error ? err.message : "";
            setError(
                msg.includes("Invalid or expired")
                    ? "الرمز غير صحيح أو منتهي الصلاحية"
                    : msg || "حدث خطأ، حاول مرة أخرى"
            );
        } finally {
            setLoading(false);
        }
    };

    const handleResend = async () => {
        setError("");
        setInfo("");

        const email = getResetEmail();
        if (!email) {
            setError("انتهت الجلسة، يرجى البدء من جديد.");
            return;
        }

        try {
            await apiPost("/auth/forgot-password", { email });
            setTimer(35);
            setInfo("تم إرسال رمز جديد إلى بريدك الإلكتروني.");
        } catch (err) {
            const msg = err instanceof Error ? err.message : "";
            setError(msg || "تعذر إعادة الإرسال، حاول مرة أخرى");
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
                    أدخل رمز التحقق
                </h1>
                <p className="text-[16px] font-medium leading-[150%] text-[#667085]">
                    أدخل رمز التحقق المكوّن من 6 أرقام اللي بعتناه على بريدك الإلكتروني:
                </p>
            </div>

            <div className="flex flex-col items-center gap-4">
                <div className="flex flex-col gap-[36px] w-full">
                    <div className="flex justify-center dir-ltr" dir="ltr">
                        <InputOTP
                            maxLength={6}
                            value={otp}
                            onChange={(val) => setOtp(val)}
                        >
                            <InputOTPGroup className="flex gap-2 sm:gap-[14px]">
                                {[0, 1, 2, 3, 4, 5].map((index) => (
                                    <InputOTPSlot
                                        key={index}
                                        index={index}
                                        className="h-[60px] w-[44px] sm:h-[82px] sm:w-[84px] rounded-[12px] border-[#D9E2EC] bg-white text-center text-[24px] font-bold text-[#262626] shadow-[1px_2px_10px_rgba(1,31,70,0.04)] focus-visible:ring-[#0151C4]"
                                    />
                                ))}
                            </InputOTPGroup>
                        </InputOTP>
                    </div>

                    {error && (
                        <p className="text-right text-[14px] font-medium text-red-600">{error}</p>
                    )}
                    {info && (
                        <p className="text-right text-[14px] font-medium text-[#2E9A93]">{info}</p>
                    )}

                    <Button
                        type="submit"
                        disabled={loading}
                        className={cn("h-[52px] w-full rounded-[12px] bg-[#0151C4] text-[16px] font-medium text-white hover:bg-[#0151C4]/90", admin && "bg-[#39C0B8] text-[16px] font-medium text-[#262626] hover:bg-[#39C0B8]/90")}
                    >
                        {loading ? "جارٍ التحقق..." : "تأكيد"}
                    </Button>
                </div>

                <div className="text-center text-[16px] font-medium leading-[150%] text-[#262626]">
                    {timer > 0 ? (
                        <span>إعادة الإرسال بعد {timer} ثانية</span>
                    ) : (
                        <button
                            type="button"
                            onClick={handleResend}
                            className="text-[#0151C4] underline hover:opacity-80"
                        >
                            إعادة إرسال الرمز الآن
                        </button>
                    )}
                </div>
            </div>
        </form>
    );
}