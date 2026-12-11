import Image from "next/image";
import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
    return (
        <main dir="ltr" className="relative flex min-h-screen items-center justify-end overflow-hidden bg-[#F7FAFC]">
            <Image
                src="/images/photo_1.jpg"
                alt=""
                fill
                priority
                className="object-cover"
            />

            <div
                className="absolute inset-0"
                style={{
                    background:
                        "linear-gradient(108.42deg, rgba(255,255,255,0.19) 27.3%, rgba(217,226,236,0.95) 54.41%)",
                }}
            />

            <div className="absolute left-6 top-[-10px] z-20 h-[76px] w-[180px] md:left-24 md:top-[60px] md:w-[231.74px]">
                <Image
                    src="/images/img3.png"
                    alt="شعار نبضة"
                    fill
                    priority
                    className="object-contain"
                />
            </div>
            {/* <div className="absolute left-[96px] top-[calc(50%-554px/2+143px)] z-10 hidden h-[554px] w-[561px] lg:block">
                <div className="relative h-full w-full">
                    <Image
                        src="/images/ph5.jpg"
                        alt="Doctor Illustration"
                        fill
                        priority
                        className="object-contain"
                    />
                </div>
            </div> */}

            <section className="relative z-10 w-full px-6 py-24 md:me-24 md:w-[420px] md:px-0">
                <LoginForm />
            </section>

        </main>
    );
}