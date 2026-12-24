"use client";

import { useMemo, useState } from "react";
import DoctorCard from "./DoctorCard";
import type { Doctor } from "@/lib/api";

/* =========================
   Filter Options
========================= */

const specialties = [
  "جلدية",
  "عظام",
  "عيون",
  "نساء وتوليد",
  "باطنة",
  "أطفال",
  "أسنان",
  "أنف وأذن وحنجرة",
  "قلب",
  "نفسي",
  "مخ وأعصاب",
  "مسالك بولية",
];

const cities = [
  "القاهرة",
  "الغربية",
  "الإسكندرية",
  "الدقهلية",
];

const specialtyAliases: Record<string, string[]> = {
  "جلدية": ["dermatology"],
  "عظام": ["orthopedics", "orthopedic"],
  "عيون": ["ophthalmology"],
  "نساء وتوليد": ["gynecology", "obstetrics"],
  "باطنة": ["internal medicine"],
  "أطفال": ["pediatrics"],
  "أسنان": ["dentistry"],
  "أنف وأذن وحنجرة": ["ent"],
  "قلب": ["cardiology"],
  "نفسي": ["psychiatry"],
  "مخ وأعصاب": ["neurology"],
  "مسالك بولية": ["urology"],
};

const cityAliases: Record<string, string[]> = {
  "القاهرة": ["cairo"],
  "الغربية": ["gharbia"],
  "الإسكندرية": ["alexandria"],
  "الدقهلية": ["dakahlia"],
};

type AvailabilityFilter = "all" | "today";

type SortOption = "recommended" | "rating" | "price";

type DoctorsDirectoryProps = {
  doctors: Doctor[];
  initialQuery?: string;
  initialCity?: string;
  initialSpecialty?: string;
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

function hasAlias(value: string, alias: string): boolean {
  return new RegExp(`(^|[^a-z])${alias}([^a-z]|$)`).test(
    value.toLowerCase()
  );
}

function matchesLabel(
  value: string,
  label: string,
  aliases: Record<string, string[]>
): boolean {
  return (
    normalize(value).includes(normalize(label)) ||
    (aliases[label] ?? []).some((alias) => hasAlias(value, alias))
  );
}

function arabicTerms(
  value: string,
  aliases: Record<string, string[]>
): string {
  return Object.entries(aliases)
    .filter(([, list]) => list.some((alias) => hasAlias(value, alias)))
    .map(([label]) => label)
    .join(" ");
}

/* =========================
   Doctors Directory
========================= */

export default function DoctorsDirectory({
  doctors: doctorList,
  initialQuery = "",
  initialCity = "",
  initialSpecialty = "",
}: DoctorsDirectoryProps) {
  const [query, setQuery] = useState(initialQuery);
  const [selectedCity, setSelectedCity] = useState(initialCity);
  const [showFilters, setShowFilters] = useState(false);

  const [selectedSpecialty, setSelectedSpecialty] =
    useState(initialSpecialty);
  const [availability, setAvailability] =
    useState<AvailabilityFilter>("all");
  const [minRating, setMinRating] = useState(0);
  const [sortBy, setSortBy] =
    useState<SortOption>("recommended");

  /* =========================
     Filtering + Sorting
  ========================= */

  const filteredDoctors = useMemo(() => {
    const normalizedQuery = normalize(query);

    const result = doctorList.filter((doctor) => {
      const searchableText = normalize(
        `${doctor.name} ${doctor.specialty} ${arabicTerms(
          doctor.specialty,
          specialtyAliases
        )} ${doctor.city ?? ""} ${arabicTerms(
          doctor.city ?? "",
          cityAliases
        )}`
      );

      const matchesQuery =
        !normalizedQuery ||
        searchableText.includes(normalizedQuery);

      const matchesSpecialty =
        !selectedSpecialty ||
        matchesLabel(doctor.specialty, selectedSpecialty, specialtyAliases);

      const matchesCity =
        !selectedCity ||
        matchesLabel(doctor.city ?? "", selectedCity, cityAliases);

      const matchesAvailability =
        availability === "all" || doctor.available;

      const matchesRating = doctor.rating >= minRating;

      return (
        matchesQuery &&
        matchesSpecialty &&
        matchesCity &&
        matchesAvailability &&
        matchesRating
      );
    });

    if (sortBy === "rating") {
      result.sort((a, b) => b.rating - a.rating);
    } else if (sortBy === "price") {
      result.sort((a, b) => a.price - b.price);
    }

    return result;
  }, [
    doctorList,
    query,
    selectedSpecialty,
    selectedCity,
    availability,
    minRating,
    sortBy,
  ]);

  /* =========================
     Filter Actions
  ========================= */

  function clearFilters() {
    setQuery("");
    setSelectedSpecialty("");
    setSelectedCity("");
    setAvailability("all");
    setMinRating(0);
    setSortBy("recommended");
  }

  function handleSpecialtyChange(specialty: string) {
    setSelectedSpecialty((current) =>
      current === specialty ? "" : specialty
    );
  }

  /* =========================
     UI
  ========================= */

  return (
    <main
      dir="rtl"
      className="min-h-screen bg-[#F7FAFC] px-4 py-8 sm:px-6 lg:px-8"
    >
      <div className="mx-auto max-w-[1200px]">

        {/* Page Header */}
        <header className="mb-6">
          <h1 className="font-cairo text-[22px] font-bold text-[#252525] sm:text-[26px]">
            ابحث عن طبيب
          </h1>

          <p className="mt-1 font-cairo text-[12px] font-medium leading-6 text-[#858585]">
            اختر الطبيب الذي تبحث عنه
          </p>
        </header>

        {/* Search Field */}
        <div className="relative mb-7">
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
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="ابحث بالاسم أو التخصص أو المدينة..."
            aria-label="البحث عن طبيب"
            className="h-[48px] w-full rounded-[9px] border border-[#E4E8EC] bg-white pr-12 pl-4 font-cairo text-[12px] font-medium text-[#333333] outline-none transition placeholder:text-[#A0A0A0] focus:border-[#39C0B8] focus:ring-2 focus:ring-[#39C0B8]/15"
          />
        </div>

        {/* Sidebar + Results */}
        <div
          className={`gap-5 ${
            showFilters
              ? "flex flex-col items-start lg:flex-row"
              : "block"
          }`}
        >
          {/* Filters Sidebar */}
          {showFilters && (
            <aside
              id="doctors-filters"
              className="mb-5 w-full shrink-0 lg:sticky lg:top-24 lg:mb-0 lg:w-[225px]"
            >
              {/* Sidebar Toolbar */}
              <div className="mb-2 flex items-center gap-2">
                <div className="flex h-[28px] flex-1 items-center justify-center gap-1 rounded-[5px] bg-[#E8EEFF] font-cairo text-[10px] font-bold text-[#2454A6]">
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    aria-hidden="true"
                    className="h-[13px] w-[13px]"
                  >
                    <path
                      d="M4 7H20M7 12H17M10 17H14"
                      stroke="currentColor"
                      strokeWidth="1.7"
                      strokeLinecap="round"
                    />
                  </svg>
                  فلترة
                </div>

                <button
                  type="button"
                  onClick={() => setSortBy("rating")}
                  className="flex h-[28px] flex-1 items-center justify-center rounded-[5px] border border-[#E5E7EB] bg-white font-cairo text-[10px] font-medium text-[#666666] transition-colors hover:border-[#2454A6]"
                >
                  الأعلى تقييماً
                </button>
              </div>

              {/* Filter Panel */}
              <div className="rounded-[9px] border border-[#E7E7E7] bg-white px-[7px] py-[5px]">

                {/* Specialty */}
                <section className="pb-3">
                  <h2 className="mb-[8px] px-[4px] font-cairo text-[12px] font-bold text-[#292929]">
                    التخصص
                  </h2>

                  <div className="space-y-[1px]">
                    {specialties.map((specialty) => {
                      const selected =
                        selectedSpecialty === specialty;

                      return (
                        <label
                          key={specialty}
                          className={`flex h-[19px] cursor-pointer items-center gap-[5px] rounded-[3px] px-[5px] font-cairo text-[10px] transition-colors duration-150 ${
                            selected
                              ? "bg-[#DCE3FA] font-bold text-[#2454A6]"
                              : "font-medium text-[#666666] hover:bg-[#F4F6FC]"
                          }`}
                        >
                          <input
                            type="radio"
                            name="doctor-specialty"
                            value={specialty}
                            checked={selected}
                            onChange={() =>
                              handleSpecialtyChange(specialty)
                            }
                            className="h-[10px] w-[10px] shrink-0 accent-[#2454A6]"
                          />

                          <span>{specialty}</span>
                        </label>
                      );
                    })}
                  </div>
                </section>

                {/* City */}
                <section className="border-t border-[#E7E7E7] py-3">
                  <h2 className="mb-[8px] px-[4px] font-cairo text-[12px] font-bold text-[#292929]">
                    المحافظة
                  </h2>

                  <div className="space-y-[1px]">
                    {cities.map((city) => {
                      const selected = selectedCity === city;

                      return (
                        <label
                          key={city}
                          className={`flex h-[19px] cursor-pointer items-center gap-[5px] rounded-[3px] px-[5px] font-cairo text-[10px] transition-colors duration-150 ${
                            selected
                              ? "bg-[#DCE3FA] font-bold text-[#2454A6]"
                              : "font-medium text-[#666666] hover:bg-[#F4F6FC]"
                          }`}
                        >
                          <input
                            type="radio"
                            name="doctor-city"
                            value={city}
                            checked={selected}
                            onChange={() => setSelectedCity(city)}
                            className="h-[10px] w-[10px] shrink-0 accent-[#2454A6]"
                          />

                          <span>{city}</span>
                        </label>
                      );
                    })}

                    <button
                      type="button"
                      onClick={() => setSelectedCity("")}
                      className="px-[5px] py-1 font-cairo text-[10px] font-medium text-[#2454A6] hover:underline"
                    >
                      جميع المحافظات
                    </button>
                  </div>
                </section>

                {/* Availability */}
                <section className="border-t border-[#E7E7E7] py-3">
                  <h2 className="mb-[8px] px-[4px] font-cairo text-[12px] font-bold text-[#292929]">
                    الإتاحة
                  </h2>

                  <div className="space-y-[1px]">
                    {[
                      { label: "الكل", value: "all" as const },
                      {
                        label: "اليوم فقط",
                        value: "today" as const,
                      },
                    ].map((option) => {
                      const selected =
                        availability === option.value;

                      return (
                        <label
                          key={option.value}
                          className={`flex h-[19px] cursor-pointer items-center gap-[5px] rounded-[3px] px-[5px] font-cairo text-[10px] transition-colors duration-150 ${
                            selected
                              ? "bg-[#DCE3FA] font-bold text-[#2454A6]"
                              : "font-medium text-[#666666] hover:bg-[#F4F6FC]"
                          }`}
                        >
                          <input
                            type="radio"
                            name="doctor-availability"
                            value={option.value}
                            checked={selected}
                            onChange={() =>
                              setAvailability(option.value)
                            }
                            className="h-[10px] w-[10px] shrink-0 accent-[#2454A6]"
                          />

                          <span>{option.label}</span>
                        </label>
                      );
                    })}
                  </div>
                </section>

                {/* Clear Filters */}
                <div className="border-t border-[#E7E7E7] py-2">
                  <button
                    type="button"
                    onClick={clearFilters}
                    className="w-full rounded-[4px] py-1 font-cairo text-[10px] font-medium text-[#2454A6] transition-colors hover:bg-[#F4F6FC]"
                  >
                    مسح الفلاتر
                  </button>
                </div>
              </div>
            </aside>
          )}

          {/* Search Results */}
          <section className="min-w-0 w-full flex-1">

            {/* Results Toolbar */}
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <p className="font-cairo text-[11px] font-medium text-[#777777]">
                  تم العثور على{" "}
                  <span className="font-bold text-[#333333]">
                    {filteredDoctors.length}
                  </span>{" "}
                  طبيب
                </p>

                <button
                  type="button"
                  onClick={() =>
                    setShowFilters((current) => !current)
                  }
                  aria-expanded={showFilters}
                  aria-controls="doctors-filters"
                  className={`inline-flex h-[34px] items-center justify-center gap-2 rounded-[7px] border px-3 font-cairo text-[11px] font-bold transition-colors duration-200 ${
                    showFilters
                      ? "border-[#2454A6] bg-[#E8EEFF] text-[#2454A6]"
                      : "border-[#E2E6E9] bg-white text-[#555555] hover:border-[#2454A6]"
                  }`}
                >
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    aria-hidden="true"
                    className="h-4 w-4"
                  >
                    <path
                      d="M4 7H20M7 12H17M10 17H14"
                      stroke="currentColor"
                      strokeWidth="1.7"
                      strokeLinecap="round"
                    />
                  </svg>

                  {showFilters ? "إخفاء الفلاتر" : "فلترة"}
                </button>
              </div>
            </div>

            {/* Doctor Cards */}
            {filteredDoctors.length > 0 ? (
              <div
                className={`grid grid-cols-1 gap-4 sm:grid-cols-2 ${
                  showFilters
                    ? "lg:grid-cols-2"
                    : "lg:grid-cols-3"
                }`}
              >
                {filteredDoctors.map((doctor) => (
                  <DoctorCard
                    key={doctor.id}
                    doctor={doctor}
                  />
                ))}
              </div>
            ) : (
              /* Empty State */
              <div className="rounded-[12px] border border-dashed border-[#DCE3E7] bg-white px-5 py-14 text-center">
                <div className="mb-3 flex justify-center">
                  <span className="flex h-12 w-12 items-center justify-center rounded-full bg-[#E1F6F4]">
                    <svg
                      viewBox="0 0 24 24"
                      fill="none"
                      aria-hidden="true"
                      className="h-6 w-6 text-[#2E9A93]"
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
                  </span>
                </div>

                <h3 className="font-cairo text-[14px] font-bold text-[#333333]">
                  لا توجد نتائج مطابقة
                </h3>

                <p className="mt-2 font-cairo text-[11px] font-medium text-[#888888]">
                  جرّب تعديل كلمات البحث أو تغيير الفلاتر.
                </p>

                <button
                  type="button"
                  onClick={clearFilters}
                  className="mt-4 rounded-[7px] bg-[#39C0B8] px-5 py-2.5 font-cairo text-[11px] font-bold text-white transition-colors hover:bg-[#33ADA6] active:bg-[#2E9A93]"
                >
                  مسح الفلاتر
                </button>
              </div>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}