
"use client";

import Image from "next/image";
import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

export default function HeroSection() {
  const router = useRouter();

  const [query, setQuery] = useState("");
  const [city, setCity] = useState("");

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const params = new URLSearchParams();

    if (query.trim()) {
      params.set("q", query.trim());
    }

    if (city.trim()) {
      params.set("city", city.trim());
    }

    const search = params.toString();

    router.push(search ? `/doctors?${search}` : "/doctors");
  }

  return (
    <section
      dir="rtl"
      className="
        relative
        isolate
        w-full
        overflow-hidden
        bg-[#F7FAFC]
      "
    >
      {/* =========================================
          BACKGROUND IMAGE
          صورة الأطباء خلف كامل القسم
      ========================================== */}
      <div className="absolute inset-0 -z-10">
        <Image
          src="/images/hero.png"
          alt=""
          fill
          priority
          sizes="100vw"
          className="
            object-cover
            object-center
          "
        />

        {/* White transparency overlay */}
        <div
          className="
            absolute
            inset-0
           
          "
        />

        {/* Fade to the page background */}
        <div
          className="
            absolute
            inset-0
            
          "
        />
      </div>

      {/* =========================================
          HERO CONTENT
      ========================================== */}
      <div
        className="
          mx-auto
          flex
          min-h-[390px]
          w-full
          max-w-[1440px]
          flex-col
          items-center
          px-4
          pb-7
          pt-16
          sm:min-h-[440px]
          sm:px-6
          sm:pt-20
          lg:min-h-[510px]
          lg:px-8
          lg:pt-[100px]
        "
      >
        {/* Heading */}
        <div className="w-full max-w-[700px] text-center">
          <h1
            className="
              font-cairo
              text-[25px]
              font-bold
              leading-[1.45]
              text-[#292929]
              sm:text-[31px]
              lg:text-[36px]
            "
          >
            احجز موعدك مع الدكتور
            <br />
            المناسب بسهولة
          </h1>

          <p
            className="
              mx-auto
              mt-2
              max-w-[560px]
              font-cairo
              text-[11px]
              font-medium
              leading-[1.9]
              text-[#777777]
              sm:text-[12px]
              lg:text-[13px]
            "
          >
            ابحث عن دكتور أو تخصص، واختر الموعد الذي يناسبك بسهولة.
          </p>
        </div>

        {/* =========================================
            BOOKING CARD
        ========================================== */}
        <div
          className="
            mt-6
            w-full
            max-w-[930px]
            rounded-[14px]
            border
            border-white/90
            bg-white/90
            p-[7px]
            shadow-[0_8px_30px_rgba(35,55,75,0.09)]
            backdrop-blur-[8px]
            sm:mt-7
            sm:p-3
            lg:mt-8
          "
        >
          {/* Booking Heading */}
          <div
            className="
              rounded-t-[9px]
              bg-[#F7FAFC]/90
              px-3
              pb-3
              pt-3
              sm:px-5
            "
          >
            <div className="mt-2 flex items-center justify-center">
<div className="mt-2 flex items-center justify-center">
    <svg
  width="36"
  height="36"
  viewBox="0 0 36 36"
  fill="none"
  xmlns="http://www.w3.org/2000/svg"
  aria-hidden="true"
>
  <path
    d="M24 28.4925H33M28.4925 33V24"
    stroke="#0151C4"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  />
  <path
    d="M24 3V9M12 3V9"
    stroke="#0151C4"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  />
  <path
    d="M4.5 15H31.5"
    stroke="#0151C4"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  />
  <path
    d="M31.5 19.5C31.5 13.8431 31.5 9.51472 29.7426 7.75735C27.9853 6 25.1568 6 19.5 6H16.5C10.8431 6 8.01472 6 6.25735 7.75735C4.5 9.51472 4.5 12.3431 4.5 18V21C4.5 26.6568 4.5 29.4853 6.25735 31.2426C8.01472 33 10.8431 33 16.5 33H21"
    stroke="#0151C4"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  />
</svg>

  </div>

<div
  className="
    rounded-t-[9px]
    bg-[#F7FAFC]/90
    px-3
    pb-3
    pt-3
    sm:px-5
  "
>
  {/* العنوان */}
  <h2
    className="
      text-center
      font-cairo
      text-[16px]
      font-bold
      text-[#0151C4]
      md:text-[32px]
    "
  >
    احجز دكتور
  </h2>

  {/* أيقونة الكالندر في المنتصف */}
  {/* <div className="mt-2 flex items-center justify-center">
    <svg
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      className="h-[20px] w-[20px] text-[#0151C4] sm:h-[23px] sm:w-[23px]"
    >
      <rect
        x="3.5"
        y="5"
        width="17"
        height="16"
        rx="2"
        stroke="currentColor"
        strokeWidth="1.5"
      />

      <path
        d="M7.5 3V7M16.5 3V7M4 9.5H20"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />

      <path
        d="M12 12V17M9.5 14.5H14.5"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  </div> */}

  {/* فحص وإجراء */}
  <p
    className="
      mt-2
      text-center
      font-cairo
      text-[10px]
      font-medium
      text-[#0151C4]
      sm:text-[18px]
    "
  >
    فحص وإجراء
  </p>


</div>

 </div>

            {/* Thin Blue Divider */}
            <div className="mt-3 h-px w-full bg-[#0151C4]/45" />
          </div>

          {/* =========================================
              SEARCH FORM
          ========================================== */}
          <form
            onSubmit={handleSearch}
            className="
              mt-[7px]
              grid
              grid-cols-1
              items-center
              gap-2
              rounded-[9px]
              border
              border-[#E4EAF0]
              bg-white/95
              p-2
              sm:grid-cols-[minmax(0,1fr)_minmax(125px,0.52fr)_auto]
              sm:gap-0
              sm:p-[5px]
            "
          >
            {/* Doctor / Specialty Search */}
            <div className="relative min-w-0">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                aria-hidden="true"
                className="
                  pointer-events-none
                  absolute
                  right-3
                  top-1/2
                  h-[15px]
                  w-[15px]
                  -translate-y-1/2
                  text-[#8B95A2]
                "
              >
                <circle
                  cx="10.8"
                  cy="10.8"
                  r="6.5"
                  stroke="currentColor"
                  strokeWidth="1.5"
                />

                <path
                  d="m16 16 4 4"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                />
              </svg>

              <input
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="ابحث عن طبيب أو تخصص..."
                aria-label="البحث عن طبيب أو تخصص"
                className="
                  h-[39px]
                  w-full
                  rounded-[6px]
                  border-0
                  bg-transparent
                  pr-9
                  pl-3
                  font-cairo
                  text-[10px]
                  font-medium
                  text-[#444444]
                  outline-none
                  placeholder:text-[#9A9A9A]
                  focus:ring-1
                  focus:ring-[#0151C4]/20
                  sm:text-[11px]
                "
              />
            </div>

            {/* City Field */}
            <div
              className="
                relative
                min-w-0
                border-t
                border-[#EDF0F2]
                sm:border-r
                sm:border-t-0
                sm:border-[#E5EAF0]
              "
            >
              <svg
                viewBox="0 0 24 24"
                fill="none"
                aria-hidden="true"
                className="
                  pointer-events-none
                  absolute
                  right-3
                  top-1/2
                  h-[15px]
                  w-[15px]
                  -translate-y-1/2
                  text-[#8B95A2]
                "
              >
                <path
                  d="M12 21C15.5 17.2 18 14.1 18 10.5C18 7.2 15.3 4.5 12 4.5C8.7 4.5 6 7.2 6 10.5C6 14.1 8.5 17.2 12 21Z"
                  stroke="currentColor"
                  strokeWidth="1.5"
                />

                <circle
                  cx="12"
                  cy="10.5"
                  r="2.2"
                  stroke="currentColor"
                  strokeWidth="1.5"
                />
              </svg>

              <input
                type="text"
                value={city}
                onChange={(event) => setCity(event.target.value)}
                placeholder="المحافظة"
                aria-label="المحافظة"
                className="
                  h-[39px]
                  w-full
                  rounded-[6px]
                  border-0
                  bg-transparent
                  pr-9
                  pl-3
                  font-cairo
                  text-[10px]
                  font-medium
                  text-[#444444]
                  outline-none
                  placeholder:text-[#999999]
                  focus:ring-1
                  focus:ring-[#0151C4]/20
                  sm:text-[11px]
                "
              />
            </div>

            {/* Search Button */}
            <button
              type="submit"
              className="
                flex
                h-[39px]
                items-center
                justify-center
                rounded-[7px]
                bg-[#0151C4]
                px-5
                font-cairo
                text-[10px]
                font-bold
                text-white
                transition-colors
                duration-200
                hover:bg-[#0145AA]
                active:bg-[#003A91]
                sm:min-w-[112px]
                sm:text-[11px]
              "
            >
              بحث عن دكتور
            </button>
          </form>
        </div>

        {/* =========================================
            SPECIALTY HELP LINK
        ========================================== */}
        <div
          className="
            mt-5
            flex
            flex-wrap
            items-center
            justify-center
            gap-2
            text-center
            sm:mt-6
          "
        >
          <p
            className="
              font-cairo
              text-[10px]
              font-medium
              text-[#555555]
              sm:text-[11px]
            "
          >
            مش عارف أي تخصص مناسب لك؟
          </p>

          <Link
            href="/questions"
            className="
              inline-flex
              min-h-[27px]
              items-center
              gap-1
              rounded-full
              bg-[#E1F6F4]/95
              px-3
              py-1
              font-cairo
              text-[10px]
              font-medium
              text-[#2B908A]
              transition-colors
              duration-200
              hover:bg-[#D3F0ED]
              hover:text-[#237F79]
              sm:text-[18px]
            "
          >
            ساعدني لاختيار التخصص
            <span aria-hidden="true" className="text-[18px]">←</span>

          </Link>
        </div>
      </div>
    </section>
  );
}
