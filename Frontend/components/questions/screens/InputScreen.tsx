"use client";

import { useRouter } from "next/navigation";

type InputScreenProps = {
  onNext: () => void;
  onBack?: () => void;
};

export default function InputScreen({ onNext, onBack }: InputScreenProps) {
  const router = useRouter();

  return (
    <main
      dir="rtl"
      className="
        min-h-[calc(100vh-68px)]
        bg-[#F7FAFC]
        px-4
        pt-5
        pb-8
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
        "
      >
        {/* Back */}
        <div className="mb-4 flex w-full justify-start">
          <button
            type="button"
            onClick={() => (onBack ? onBack() : router.back())}
            className="
              inline-flex
              items-center
              gap-1.5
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
        </div>

        {/* Header */}
        <div className="w-full text-center">
          <h1
            className="
              font-cairo
              text-[19px]
              font-bold
              leading-snug
              text-[#262626]
              sm:text-[22px]
            "
          >
            احكي لنا إيه اللي حاسس بيه
          </h1>

          <p
            className="
              mx-auto
              mt-2
              max-w-[540px]
              font-cairo
              text-[13px]
              font-medium
              leading-[1.7]
              text-[#667085]
              sm:text-[16px]
            "
          >
            صف الأعراض أو الشكوى التي تريد معرفة التخصص المناسب لها.
          </p>
        </div>

        {/* Answer Card */}
        <div
          className="
            mt-5
            w-full
            rounded-[16px]
            border
            border-[#E7EDF3]
            bg-white
            p-4
            shadow-[0_2px_8px_rgba(16,24,40,0.04)]
          "
        >
          <textarea
            placeholder="مثال: عندي ألم في الصدر وضيق تنفس من 3 أيام، مع تعب عام........."
            aria-label="وصف الأعراض"
            className="
              block
              h-[110px]
              w-full
              resize-none
              rounded-[12px]
              border
              border-[#ECF0F5]
              bg-white
              px-[18px]
              py-3.5
              font-cairo
              text-[12px]
              font-medium
              leading-[1.9]
              text-[#444444]
              outline-none
              transition
              placeholder:text-[#A9A9A9]
              focus:border-[#39C0B8]
              focus:ring-2
              focus:ring-[#39C0B8]/15
              sm:h-[130px]
              sm:text-[14px]
            "
          />

          {/* Privacy */}
          <div className="mt-3 flex items-center gap-3 sm:mt-4">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
              className="shrink-0"
            >
              <path
                d="M7 10V7a5 5 0 0 1 10 0v3"
                stroke="#8A93A6"
                strokeWidth="1.7"
                strokeLinecap="round"
              />
              <rect
                x="4"
                y="10"
                width="16"
                height="11"
                rx="2.5"
                stroke="#8A93A6"
                strokeWidth="1.7"
              />
              <circle cx="12" cy="15.5" r="1.2" fill="#8A93A6" />
            </svg>

            <p
              className="
                font-cairo
                text-[11px]
                font-medium
                leading-[1.8]
                text-[#444444]
                sm:text-[14px]
              "
            >
              لا تشارك اسمك أو رقم هاتفك أو أي معلومات شخصية هنا.
            </p>
          </div>
        </div>

        {/* Alert */}
        <div
          className="
            mt-6
            flex
            w-full
            items-center
            gap-3
            rounded-[14px]
            border
            border-[#FBECD6]
            bg-[#FFF5E6]
            px-4
            py-4
            text-right
          "
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="h-5 w-5 shrink-0 sm:h-[22px] sm:w-[22px]"
          >
            <path
              d="M12 3.5 2.8 19.5h18.4L12 3.5Z"
              stroke="#FFAF39"
              strokeWidth="1.7"
              strokeLinejoin="round"
            />
            <path
              d="M12 10v4.5"
              stroke="#FFAF39"
              strokeWidth="1.8"
              strokeLinecap="round"
            />
            <circle cx="12" cy="17.2" r="1" fill="#FFAF39" />
          </svg>

          <p
            className="
              font-cairo
              text-[11px]
              font-medium
              leading-[1.7]
              text-[#444444]
              sm:text-[14px]
            "
          >
            إذا كانت الأعراض شديدة أو مفاجئة، توجه فورًا لأقرب قسم طوارئ دون
            انتظار.
          </p>
        </div>

        {/* Next */}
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
            text-[#262626]
            transition-colors
            duration-200
            hover:bg-[#33ADA6]
            active:bg-[#2E9A93]
            sm:mt-16
            sm:h-[52px]
            sm:text-[15px]
          "
        >
          متابعة
        </button>
      </div>
    </main>
  );
}