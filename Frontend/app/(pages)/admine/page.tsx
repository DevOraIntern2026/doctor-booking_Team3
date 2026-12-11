"use client";

import * as React from "react";
import { Hospital, ShieldCheck } from "lucide-react";
import Link from "next/link";

import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
    Field,
    FieldDescription,
    FieldGroup,
} from "@/components/ui/field";

export function AdminGatewayComponent({
    className,
    ...props
}: React.ComponentProps<"div">) {
    return (
        <div
            dir="rtl"
            className={cn(
                "relative flex min-h-screen w-full items-center justify-center bg-[#F7FAFC] p-4 font-cairo border border-[#D9E2EC] shadow-[1px_2px_10px_rgba(1,31,70,0.04)]",
                className
            )}
            {...props}
        >
            {/* خلفية التدرج اللوني والصورة */}
            <div
                className="absolute inset-0 z-0 bg-cover bg-center opacity-40"
                style={{ backgroundImage: "url('/image.png')" }}
            />
            <div className="absolute inset-0 z-0 bg-gradient-to-tr from-[rgba(217,226,236,0.85)] via-[rgba(217,226,236,0.85)] to-[rgba(255,255,255,0.17)]" />

            {/* المحتوى الرئيسي (Frame 2147231177) */}
            <div className="relative z-10 flex w-full max-w-[1108px] flex-col items-center gap-[84px] py-12">

                {/* الترويسة والشعار (Frame 2147231168) */}
                <div className="flex flex-col items-center gap-3 text-center">
                    {/* الشعار */}
                    <div className="flex items-center justify-center gap-[6.77px]">
                        <div className="flex h-[67.89px] w-[68.78px] items-center justify-center bg-[url('/WhatsApp_Image_2026-09-28_at_10.27.31_PM-removebg-preview.png')] bg-cover bg-center" />
                        <div className="flex h-[42.88px] w-[131.45px] items-center justify-center bg-[url('/WhatsApp_Image_2026-09-28_at_10.27.31_PM-removebg-preview.png')] bg-cover bg-center" />
                    </div>

                    {/* العوالم النصية */}
                    <div className="flex flex-col items-center gap-2.5">
                        <h1 className="text-[32px] font-bold leading-[125%] text-[#262626]">
                            مرحبًا بك في إدارة نبضة
                        </h1>
                        <p className="max-w-[707px] text-[24px] font-medium leading-[136%] text-[#667085]">
                            منصة موحدة لإدارة الأطباء والمرضى والمواعيد ومتابعة عمليات المنصة.
                        </p>
                    </div>
                </div>

                {/* بطاقة دخول المسؤولين (Frame 2147231176 / 1173) */}
                <div className="flex flex-col items-center gap-[72px] w-full">
                    <div className="flex w-full max-w-[558px] flex-col items-center justify-center gap-6 rounded-[16px] bg-white p-6 shadow-[-2px_2px_13px_rgba(1,31,70,0.08)]">

                        {/* تفاصيل البطاقة والأيقونة */}
                        <div className="flex flex-col items-center gap-8 w-full max-w-[398px]">
                            <div className="flex flex-col items-center gap-3 w-full">
                                {/* أيقونة المستشفى الخلفية */}
                                <div className="flex h-[52px] w-[52px] items-center justify-center rounded-[10px] bg-[#EBF9F8] text-[#2E9A93]">
                                    <Hospital className="size-8" />
                                </div>

                                <div className="flex flex-col items-center gap-2 text-center">
                                    <h2 className="text-[26px] font-bold leading-[131%] text-[#262626]">
                                        دخول المسؤولين
                                    </h2>
                                    <p className="text-[16px] font-medium leading-[150%] text-[#667085]">
                                        إدارة خدمات المنصة ومتابعة العمليات اليومية من مكان واحد.
                                    </p>
                                </div>
                            </div>

                            {/* زر دخول المسؤولين */}
                            <FieldGroup className="w-full gap-4">
                                <Field>
                                    <Button
                                        type="button"
                                        className="h-[52px] w-full rounded-[12px] bg-[#39C0B8] text-[16px] font-medium text-[#262626] hover:bg-[#39C0B8]/90"
                                    >
                                        دخول المسؤولين
                                    </Button>
                                </Field>

                                {/* ملاحظة الدعوة */}
                                <FieldDescription className="flex items-center justify-center gap-2.5 text-[16px] font-medium text-[#667085]">
                                    <ShieldCheck className="size-6 text-[#667085]" />
                                    <span>حسابات المسؤولين متاحة من خلال دعوة فقط.</span>
                                </FieldDescription>
                            </FieldGroup>
                        </div>
                    </div>

                    {/* مساعدة / تواصل مع الدعم */}
                    <div className="flex items-center gap-1 text-[18px]">
                        <span className="font-medium text-[#667085]">بحاجة إلى مساعدة؟</span>
                        <Link
                            href="/support"
                            className="font-bold text-[#2E9A93] underline-offset-4 hover:underline"
                        >
                            تواصل مع فريق الدعم
                        </Link>
                    </div>

                </div>

            </div>
        </div>
    );
}
export default AdminGatewayComponent;