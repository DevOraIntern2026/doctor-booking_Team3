import Image from "next/image";
import Link from "next/link";

type Doctor = {
  id: string | number;
  name: string;
  specialty: string;
  rating: number;
  price: number;
  available: boolean;
  image: string;
};

type DoctorCardProps = {
  doctor: Doctor;
};

export default function DoctorCard({ doctor }: DoctorCardProps) {
  return (
    <article
      dir="rtl"
      className="
        relative
        h-[413px]
        w-full
        overflow-hidden
        rounded-[14px]
        border
        border-[#D9D9D9]
        bg-[#F7FAFC]
      "
    >
      {/* =====================================================
          DOCTOR IMAGE
      ====================================================== */}
      <div className="absolute inset-0">
        <Image
          src={doctor.image}
          alt={doctor.name}
          fill
          sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw"
          className="object-cover object-top"
        />

        {/* التلاشي: يبدأ من ~28% ويقوى حتى ~55% ثم يثبت */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 bottom-0 h-[72%]"
          style={{
            background:
              "linear-gradient(to bottom, rgba(247,250,252,0) 0%, rgba(247,250,252,0.55) 12%, rgba(247,250,252,0.7) 21%, rgba(247,250,252,0.85) 29%, rgba(247,250,252,0.9) 36%, rgba(247,250,252,0.88) 100%)",
          }}
        />
      </div>

      {/* =====================================================
          CONTENT
      ====================================================== */}
      <div className="relative z-10 flex h-full flex-col px-5 pt-5 pb-[18px]">
        {/* TOP BADGES */}
        <div  className="flex items-start justify-between">
          {/* Rating */}
          <span dir="ltr"
            className="
              inline-flex
              h-[28px]
              items-center
              gap-1
              rounded-[8px]
              bg-[#E6EEF9]
              px-2.5
              font-cairo
              text-[13px]
              font-medium
              text-[#444444]
            "
          >
            {doctor.rating}
            <span className="text-[14px] leading-none text-[#FF9800]">★</span>
          </span>

          {/* Available */}
          {doctor.available ? (
            <span
              className="
                inline-flex
                h-[28px]
                items-center
                gap-1.5
                rounded-[8px]
                bg-[#EDFAED]
                px-2.5
                font-cairo
                text-[11px]
                font-medium
                text-[#3DAA48]
              "
            >
              <span className="h-[6px] w-[6px] rounded-full bg-[#4CAF50]" />
              متاح اليوم
            </span>
          ) : (
            <span />
          )}
        </div>

        {/* يدفع المعلومات للأسفل */}
        <div className="flex-1" />

        {/* DOCTOR INFORMATION */}
        <div className="text-center">
          {/* Name */}
          <h3 className="font-cairo text-[16px] font-bold leading-[1.7] text-[#2E2E2E]">
            {doctor.name}
          </h3>

          {/* Specialty */}
          <div className="mx-auto mt-2 w-fit rounded-full bg-[#D9E5F6] px-5 py-[7px]">
            <p className="font-cairo text-[12px] font-medium leading-none text-[#475467]">
              {doctor.specialty}
            </p>
          </div>

          {/* Time + Location */}
          <div
            className="
              mt-2
              flex
              items-center
              justify-between
              px-4
              font-cairo
              text-[12px]
              font-medium
              text-[#6B7385]
            "
          >
            {/* Time */}
            <span className="flex items-center gap-1.5">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="12" cy="12" r="8.5" stroke="currentColor" strokeWidth="1.7" />
                <path
                  d="M12 7V12L15 14"
                  stroke="currentColor"
                  strokeWidth="1.7"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              آخر موعد: 6:30 م
            </span>

            {/* Location */}
            <span className="flex items-center gap-1.5">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path
                  d="M12 21C15.5 17.2 18 14.1 18 10.5C18 7.2 15.3 4.5 12 4.5C8.7 4.5 6 7.2 6 10.5C6 14.1 8.5 17.2 12 21Z"
                  stroke="currentColor"
                  strokeWidth="1.7"
                />
                <circle cx="12" cy="10.5" r="2.2" stroke="currentColor" strokeWidth="1.7" />
              </svg>
              المهندسين · الجيزة
            </span>
          </div>

          {/* Price */}
          <p className="mt-3 font-cairo text-[13px] font-bold text-[#555555]">
            يبدأ من {doctor.price} جنيه
          </p>
        </div>

        {/* ACTION BUTTONS */}
        <div className="mt-[18px] flex w-full items-center gap-3">
          {/* Profile - RIGHT */}
          <Link
            href={`/doctors/${doctor.id}`}
            className="
              flex
              h-[44px]
              flex-1
              items-center
              justify-center
              rounded-[12px]
              border
              border-[#0151C4]
              bg-white/25
              px-3
              font-cairo
              text-[14px]
              font-bold
              text-[#0151C4]
              transition-colors
              duration-200
              hover:bg-white/60
              active:bg-white/80
            "
          >
            عرض الملف
          </Link>

          {/* Quick Booking - LEFT */}
          <Link
            href={`/doctors/${doctor.id}/booking`}
            className="
              flex
              h-[44px]
              flex-[1.6]
              items-center
              justify-center
              rounded-[12px]
              bg-[#0151C4]
              px-3
              font-cairo
              text-[14px]
              font-bold
              text-white
              transition-colors
              duration-200
              hover:bg-[#0143A3]
              active:bg-[#013A8C]
            "
          >
            حجز سريع
          </Link>
        </div>
      </div>
    </article>
  );
}