
"use client";

import { useEffect } from "react";
import Link from "next/link";

type AuthPromptModalProps = {
  isOpen: boolean;
  onClose: () => void;
};

export default function AuthPromptModal({
  isOpen,
  onClose,
}: AuthPromptModalProps) {
  useEffect(() => {
    if (!isOpen) return;

    const previousOverflow = document.body.style.overflow;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    document.body.style.overflow = "hidden";
    document.addEventListener("keydown", handleKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      className="
        fixed
        inset-0
        z-[100]
        flex
        items-center
        justify-center
        bg-[#172033]/45
        px-4
        py-6
        backdrop-blur-[2px]
      "
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      {/* Modal */}
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-modal-title"
        dir="rtl"
        className="
          relative
          w-full
          max-w-[410px]
          rounded-[16px]
          border
          border-[#E8EDF2]
          bg-white
          px-5
          py-8
          shadow-[0_20px_60px_rgba(0,0,0,0.16)]
          sm:px-8
          sm:py-9
        "
      >
        {/* Close Button */}
        <button
          type="button"
          onClick={onClose}
          aria-label="إغلاق النافذة"
          className="
            absolute
            left-4
            top-4
            flex
            h-8
            w-8
            items-center
            justify-center
            rounded-full
            text-[#888888]
            transition-colors
            hover:bg-[#F0F4F7]
            hover:text-[#333333]
          "
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            className="h-5 w-5"
            aria-hidden="true"
          >
            <path
              d="M6 6L18 18M18 6L6 18"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
            />
          </svg>
        </button>

        {/* Heading */}
        <div className="text-center">
          <h2
            id="auth-modal-title"
            className="
              font-cairo
              text-[19px]
              font-bold
              leading-[1.8]
              text-[#292929]
              sm:text-[21px]
            "
          >
            سجل دخولك للمتابعة
          </h2>

          <p
            className="
              mt-2
              font-cairo
              text-[11px]
              font-medium
              leading-6
              text-[#888888]
            "
          >
            سجل دخولك لتتمكن من متابعة حجز موعدك.
          </p>
        </div>

        {/* Login Button */}
        <Link
          href="/login"
          onClick={onClose}
          className="
            mt-7
            flex
            min-h-[46px]
            w-full
            items-center
            justify-center
            rounded-[8px]
            bg-[#0151C4]
            px-4
            font-cairo
            text-[12px]
            font-bold
            text-white
            transition-colors
            duration-200
            hover:bg-[#0145AA]
            active:bg-[#003A91]
          "
        >
          تسجيل الدخول
        </Link>

        {/* OR Divider */}
        <div className="my-5 flex items-center gap-3">
          <span className="h-px flex-1 bg-[#E8EBEF]" />

          <span className="font-cairo text-[11px] font-medium text-[#999999]">
            أو
          </span>

          <span className="h-px flex-1 bg-[#E8EBEF]" />
        </div>

        {/* Google Sign-in */}
        <Link
          href="/auth/google"
          onClick={onClose}
          className="
            flex
            min-h-[46px]
            w-full
            items-center
            justify-center
            gap-3
            rounded-[8px]
            border
            border-[#DDE2E8]
            bg-white
            px-4
            font-cairo
            text-[11px]
            font-bold
            text-[#444444]
            transition-colors
            duration-200
            hover:bg-[#F7FAFC]
            hover:border-[#C7D0DA]
            active:bg-[#EEF2F6]
          "
        >
          {/* Google G Icon */}
          <svg
            viewBox="0 0 48 48"
            className="h-[19px] w-[19px] shrink-0"
            aria-hidden="true"
          >
            <path
              fill="#4285F4"
              d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11c-.5 2.5-1.9 4.7-4.1 6.2v5.1h6.6c3.9-3.6 6.1-8.9 6.1-15z"
            />
            <path
              fill="#34A853"
              d="M24 44c5.5 0 10.1-1.8 13.5-4.9l-6.6-5.1c-1.8 1.2-4.1 1.9-6.9 1.9-5.3 0-9.8-3.6-11.4-8.4H5.8v5.3C9.2 39.5 16.1 44 24 44z"
            />
            <path
              fill="#FBBC05"
              d="M12.6 27.5c-.4-1.2-.7-2.5-.7-3.8s.2-2.6.7-3.8v-5.3H5.8C4.4 17.4 3.6 20.4 3.6 23.7s.8 6.3 2.2 9.1l6.8-5.3z"
            />
            <path
              fill="#EA4335"
              d="M24 9.5c3 0 5.7 1 7.8 3l5.8-5.8C34.1 3.6 29.5 1.5 24 1.5 16.1 1.5 9.2 6 5.8 12.8l6.8 5.3C14.2 13.1 18.7 9.5 24 9.5z"
            />
          </svg>

          <span>المتابعة باستخدام جوجل</span>
        </Link>

        {/* Register */}
        <p
          className="
            mt-6
            text-center
            font-cairo
            text-[11px]
            font-medium
            text-[#777777]
          "
        >
          ليس لديك حساب؟{" "}

          <Link
            href="/register"
            onClick={onClose}
            className="
              font-bold
              text-[#0151C4]
              transition-colors
              hover:text-[#0145AA]
            "
          >
            إنشاء حساب
          </Link>
        </p>
      </section>
    </div>
  );
}