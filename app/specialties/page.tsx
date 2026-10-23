"use client";

import { useMemo, useState } from "react";
import SpecialtyCard from "@/components/specialties/SpecialtyCard";
import { specialties } from "@/data/specialties";

type SpecialProps = {
  initialQuery?: string;
};

/* =========================
   Text Normalization
========================= */
function normalize(value: string): string {
  return value
    .trim()
    .toLocaleLowerCase("ar")
    .replace(/[\u064B-\u065F\u0670]/g, "")
    .replace(/[أإآ]/g, "ا")
    .replace(/ى/g, "ي");
}

export default function SpecialtiesPage({ initialQuery = "" }: SpecialProps) {
  const [draft, setDraft] = useState(initialQuery); // ما يكتبه المستخدم
  const [query, setQuery] = useState(initialQuery); // البحث المُطبّق

  const filtered = useMemo(() => {
    const q = normalize(query);
    if (!q) return specialties;
    // غيّر name إلى اسم الحقل الفعلي في data/specialties إن كان مختلفاً
    return specialties.filter((s) => normalize(s.name).includes(q));
  }, [query]);

  return (
    <main
      dir="rtl"
      className="min-h-screen bg-[#F7FAFC] px-4 py-8 sm:px-6 sm:py-10 lg:px-8"
    >
      <div className="mx-auto max-w-[1240px]">
        {/* Page Heading */}
        <header className="mb-8 sm:mb-10">
          <h1 className="font-cairo text-[22px] font-bold text-[#292929] sm:text-[26px]">
            التخصصات الطبية
          </h1>

          <p className="mt-2 font-cairo text-[11px] font-medium leading-6 text-[#888888] sm:text-[13px]">
            اختر التخصص الذي تبحث عنه
          </p>
        </header>

        {/* Search Field */}
        <form
          role="search"
          onSubmit={(e) => {
            e.preventDefault();
            setQuery(draft);
          }}
          className="relative mb-8 sm:mb-10"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="pointer-events-none absolute right-4 top-1/2 h-5 w-5 -translate-y-1/2 text-[#929292]"
          >
            <circle
              cx="10.8"
              cy="10.8"
              r="6.8"
              stroke="currentColor"
              strokeWidth="1.7"
            />
            <path
              d="m16 16 4 4"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
            />
          </svg>

          <input
            type="search"
            value={draft}
            onChange={(e) => {
              setDraft(e.target.value);
              if (e.target.value === "") setQuery("");
            }}
            placeholder="ابحث عن تخصص..."
            aria-label="البحث عن تخصص"
            className="
              h-[56px]
              w-full
              rounded-[12px]
              bg-white
              pr-12
              pl-[110px]
              font-cairo
              text-[12px]
              font-medium
              text-[#333333]
              outline-none
              transition
              placeholder:text-[#A0A0A0]
              focus:ring-2
              focus:ring-[#0151C4]/15
              sm:h-[64px]
              sm:text-[13px]
            "
          />

          <button
            type="submit"
            className="
              absolute
              left-3
              top-1/2
              h-[34px]
              w-[84px]
              -translate-y-1/2
              rounded-[8px]
              bg-[#0151C4]
              font-cairo
              text-[12px]
              font-bold
              text-white
              transition-all
              duration-200
              hover:bg-[#0143A3]
              active:scale-95
              sm:h-[36px]
              sm:w-[88px]
              sm:text-[13px]
            "
          >
            بحث
          </button>
        </form>

        {/* Specialty Cards */}
        {filtered.length > 0 ? (
          <div
            className="
              grid
              grid-cols-2
              gap-3
              sm:grid-cols-3
              sm:gap-4
              md:grid-cols-4
              lg:grid-cols-6
              lg:gap-x-10
              lg:gap-y-8
            "
          >
            {filtered.map((specialty) => (
              <SpecialtyCard key={specialty.slug} specialty={specialty} />
            ))}
          </div>
        ) : (
          <p className="py-16 text-center font-cairo text-[13px] font-medium text-[#888888]">
            لا توجد تخصصات مطابقة لبحثك.
          </p>
        )}
      </div>
    </main>
  );
}