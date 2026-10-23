"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

type IntroScreenProps = {
  onNext: () => void;
  onBack?: () => void;
};

export default function IntroScreen({ onNext, onBack }: IntroScreenProps) {
  const router = useRouter();

  return (
    <main
      dir="rtl"
      className="
        min-h-[calc(100vh-68px)]
        bg-[#F7FAFC]
        px-4
        py-8
        sm:px-6
        lg:px-8
      "
    >
      <div
        className="
          mx-auto
          flex
          w-full
          max-w-[760px]
          flex-col
          items-center
          text-center
        "
      >
        {/* Back */}
        <button
          type="button"
          onClick={() => (onBack ? onBack() : router.back())}
          className="
            mb-4
            inline-flex
            items-center
            gap-1.5
            self-start
            font-cairo
            text-[12px]
            font-medium
            text-[#667085]
            transition-colors
            duration-200
            hover:text-[#0151C4]
            sm:text-[13px]
          "
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="h-4 w-4"
          >
            <path
              d="M4 12h16m0 0-6-6m6 6-6 6"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          رجوع
        </button>

        {/* Icon */}
        <div
          className="
            mb-5
            flex
            h-[76px]
            w-[76px]
            items-center
            justify-center
            rounded-full
            bg-[#E1F6F4]
            sm:h-[92px]
            sm:w-[92px]
          "
        >
          <svg
            viewBox="0 0 64 64"
            fill="none"
            aria-hidden="true"
            className="h-[46px] w-[46px] sm:h-[54px] sm:w-[54px]"
          >
            <path
              d="M30 9C18.4 9 9 17 9 27.5S18.4 46 30 46c2.3 0 4.5-.3 6.6-.9L45 50l-1.8-8.5C47.6 38.4 51 33.4 51 27.5 51 17 41.6 9 30 9Z"
              stroke="#2E9A93"
              strokeWidth="2.6"
              strokeLinejoin="round"
            />
            <path
              d="M25 24h11M22 31h16"
              stroke="#2E9A93"
              strokeWidth="3.2"
              strokeLinecap="round"
            />
          </svg>
        </div>

        {/* Title */}
        <h1
          className="
            font-cairo
            text-[21px]
            font-bold
            leading-snug
            text-[#262626]
            sm:text-[26px]
          "
        >
          مش عارف أنهي تخصص مناسب ليك؟
        </h1>

        {/* Description */}
        <p
          className="
            mt-3
            max-w-[460px]
            font-cairo
            text-[13px]
            font-medium
            leading-[1.7]
            text-[#667085]
            sm:text-[16px]
          "
        >
          اكتب الأعراض التي تشعر بها، وسيساعدك المساعد في تحديد التخصصات
          المناسبة لبدء رحلة الحجز.
        </p>

        {/* Alert */}
        <div
          className="
            mt-5
            flex
            w-full
            items-center
            gap-3
            rounded-[14px]
            border
            border-[#FFEACB]
            bg-[#FFF5E6]
            px-4
            py-3.5
            text-right
            sm:py-4
          "
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="h-[20px] w-[20px] shrink-0 sm:h-[22px] sm:w-[22px]"
          >
            <circle cx="12" cy="12" r="10" stroke="#FFAF39" strokeWidth="1.6" />
            <path
              d="M12 11v5.5"
              stroke="#FFAF39"
              strokeWidth="1.8"
              strokeLinecap="round"
            />
            <circle cx="12" cy="7.7" r="1.1" fill="#FFAF39" />
          </svg>

          <p
            className="
              max-w-[560px]
              font-cairo
              text-[12px]
              font-medium
              leading-[1.7]
              text-[#777777]
              sm:text-[15px]
            "
          >
            المساعد يقدم{" "}
            <strong className="font-bold text-[#333333]">
              إرشادًا لاختيار التخصص
            </strong>
            ، وليس تشخيصًا طبيًا. في حالات الطوارئ، توجه فورًا لأقرب مستشفى.
          </p>
        </div>

        {/* Start */}
        <button
          type="button"
          onClick={onNext}
          className="
            mt-10
            h-[48px]
            w-full
            rounded-[12px]
            bg-[#39C0B8]
            font-cairo
            text-[13px]
            font-semibold
            text-[#17403D]
            transition-colors
            duration-200
            hover:bg-[#33ADA6]
            active:bg-[#2E9A93]
            sm:mt-[90px]
            sm:h-[54px]
            sm:text-[15px]
          "
        >
          ابدأ الآن
        </button>

        {/* Footer */}
        <Link
          href="/doctors"
          className="
            mt-5
            font-cairo
            text-[12px]
            font-medium
            text-[#8A93A6]
            transition-colors
            duration-200
            hover:text-[#0151C4]
            sm:text-[14px]
          "
        >
          البحث عن طبيب مباشرة
        </Link>
      </div>
    </main>
  );
}