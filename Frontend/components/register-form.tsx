"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { User, Mail, Lock, Eye, EyeOff } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiPost } from "@/lib/api";

const REGISTER_PATH = "/auth/register";

export function RegisterForm({ className, ...props }: React.ComponentPropsWithoutRef<"form">) {
    const router = useRouter();
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const [formData, setFormData] = useState({
        fullName: "",
        email: "",
        password: "",
    });

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const { name, value } = e.target;
        setFormData((prev) => ({ ...prev, [name]: value }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);
        try {
            await apiPost(REGISTER_PATH, {
                full_name: formData.fullName,
                email: formData.email,
                password: formData.password,
            });
            router.push("/login");
        } catch (err) {
            const msg = err instanceof Error ? err.message : "";
            setError(
                msg.includes("already registered")
                    ? "هذا البريد الإلكتروني مسجل بالفعل"
                    : msg || "حدث خطأ، حاول مرة أخرى"
            );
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
            <div className="flex flex-col gap-[10px] text-right">
                <h1 className="text-[26px] font-bold leading-[131%] text-[#262626]">
                    أنشئ حسابك في نبضة
                </h1>
                <p className="text-[16px] font-medium leading-[150%] text-[#667085]">
                    ابدأ رحلتك لحجز مواعيدك الطبية بسهولة.
                </p>
            </div>

            <div className="flex flex-col gap-[20px]">
                <div className="flex flex-col gap-[36px]">
                    <div className="flex flex-col gap-[16px]">
                        <div className="flex flex-col gap-[8px]">
                            <label htmlFor="fullName" className="text-right text-[18px] font-medium leading-[144%] text-[#262626]">
                                الاسم بالكامل
                            </label>
                            <div className="relative">
                                <Input
                                    id="fullName"
                                    name="fullName"
                                    type="text"
                                    value={formData.fullName}
                                    onChange={handleChange}
                                    placeholder="أدخل اسمك بالكامل"
                                    required
                                    minLength={2}
                                    className="h-[52px] w-full rounded-[12px] border-[#D9E2EC] bg-white pe-[44px] ps-[16px] text-[14px] font-normal text-[#262626] shadow-[1px_2px_10px_rgba(1,31,70,0.04)] placeholder:text-[#949494] focus-visible:ring-[#0151C4]"
                                />
                                <User className="pointer-events-none absolute end-4 top-1/2 size-5 -translate-y-1/2 text-[#949494]" />
                            </div>
                        </div>

                        <div className="flex flex-col gap-[8px]">
                            <label htmlFor="email" className="text-right text-[18px] font-medium leading-[144%] text-[#262626]">
                                البريد الإلكتروني
                            </label>
                            <div className="relative">
                                <Input
                                    id="email"
                                    name="email"
                                    type="email"
                                    value={formData.email}
                                    onChange={handleChange}
                                    placeholder="أدخل بريدك الإلكتروني"
                                    required
                                    className="h-[52px] w-full rounded-[12px] border-[#D9E2EC] bg-white pe-[44px] ps-[16px] text-[14px] font-normal text-[#262626] shadow-[1px_2px_10px_rgba(1,31,70,0.04)] placeholder:text-[#949494] focus-visible:ring-[#0151C4]"
                                />
                                <Mail className="pointer-events-none absolute end-4 top-1/2 size-5 -translate-y-1/2 text-[#949494]" />
                            </div>
                        </div>

                        <div className="flex flex-col gap-[8px]">
                            <label htmlFor="password" className="text-right text-[18px] font-medium leading-[144%] text-[#262626]">
                                كلمة المرور
                            </label>
                            <div className="relative">
                                <Input
                                    id="password"
                                    name="password"
                                    type={showPassword ? "text" : "password"}
                                    value={formData.password}
                                    onChange={handleChange}
                                    placeholder="أدخل كلمة المرور"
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
                            <p className="text-right text-[14px] font-medium leading-[150%] text-[#5C6578]">
                                يجب أن تحتوي كلمة المرور على 8 أحرف أو أرقام على الأقل.
                            </p>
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
                        {loading ? "جارٍ إنشاء الحساب..." : "أنشئ حسابك"}
                    </Button>
                </div>

                <div className="flex flex-col gap-[20px]">
                    <div className="flex items-center justify-center gap-[12px] py-2">
                        <div className="h-[1px] w-full bg-[#B9B9B9]" />
                        <span className="text-[18px] font-medium text-[#6F6F6F]">أو</span>
                        <div className="h-[1px] w-full bg-[#B9B9B9]" />
                    </div>

                    <div className="flex flex-col items-center gap-[16px]">
                        <button
                            type="button"
                            className="flex h-[52px] w-full items-center justify-center gap-[12px] rounded-[12px] border border-[#D9E2EC] bg-[#F7FAFC] text-[14px] font-normal text-[#262626] hover:bg-gray-100"
                        >
                            <svg className="size-6" viewBox="0 0 24 24">
                                <path
                                    fill="#4285F4"
                                    d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                                />
                                <path
                                    fill="#34A853"
                                    d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                                />
                                <path
                                    fill="#FBBC05"
                                    d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
                                />
                                <path
                                    fill="#EA4335"
                                    d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
                                />
                            </svg>
                            <span>المتابعة باستخدام Google</span>
                        </button>

                        <div className="flex items-center gap-[4px] text-[16px]">
                            <span className="font-medium text-[#667085]">لديك حساب بالفعل؟</span>
                            <Link href="/login" className="font-medium text-[#0151C4] hover:underline">
                                تسجيل الدخول
                            </Link>
                        </div>

                        <p className="text-center text-[14px] font-medium text-[#667085]">
                            بإنشاء حساب، فإنك توافق على الشروط والأحكام وسياسة الخصوصية.
                        </p>
                    </div>
                </div>
            </div>
        </form>
    );
}