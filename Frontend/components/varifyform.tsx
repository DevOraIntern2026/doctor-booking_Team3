"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation"; // 1. استيراد الراوتر
import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
    InputOTP,
    InputOTPGroup,
    InputOTPSlot,
} from "@/components/ui/input-otp";

export function VerifyCodeForm({ className, ...props }: React.ComponentPropsWithoutRef<"form">) {
    const router = useRouter();
    const [otp, setOtp] = useState("");
    const [timer, setTimer] = useState(35);

    useEffect(() => {
        if (timer > 0) {
            const interval = setInterval(() => setTimer((prev) => prev - 1), 1000);
            return () => clearInterval(interval);
        }
    }, [timer]);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        console.log("Submitted OTP:", otp);

        router.push("/new-password");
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
                    href="/login"
                    className="flex items-center gap-2 text-base font-medium text-[#0151C4] hover:underline"
                >
                    <ArrowRight className="size-5 text-[#0151C4]" />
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
                            <InputOTPGroup className="flex gap-[14px]">
                                {[0, 1, 2, 3, 4, 5].map((index) => (
                                    <InputOTPSlot
                                        key={index}
                                        index={index}
                                        className="h-[82px] w-[84px] rounded-[12px] border-[#D9E2EC] bg-white text-center text-[24px] font-bold text-[#262626] shadow-[1px_2px_10px_rgba(1,31,70,0.04)] focus-visible:ring-[#0151C4]"
                                    />
                                ))}
                            </InputOTPGroup>
                        </InputOTP>
                    </div>

                    <Button
                        type="submit"
                        className="h-[52px] w-full rounded-[12px] bg-[#0151C4] text-[16px] font-medium text-white hover:bg-[#0151C4]/90"
                    >
                        تأكيد
                    </Button>
                </div>

                <div className="text-center text-[16px] font-medium leading-[150%] text-[#262626]">
                    {timer > 0 ? (
                        <span>إعادة الإرسال بعد {timer} ثانية</span>
                    ) : (
                        <button
                            type="button"
                            onClick={() => setTimer(35)}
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