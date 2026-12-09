{/*  */}


import Link from "next/link";
import DoctorCard from "./DoctorCard";
import { doctors } from "@/data/doctors";

export default function DoctorsSection() {
  const featuredDoctors = doctors.slice(0, 3);

  return (
    <section
      dir="rtl"
      className="
        bg-[#F7FAFC]
        px-4
        py-14
        sm:px-6
        lg:px-8
      "
    >
      <div className="mx-auto w-full max-w-[1200px]">

        {/* Section Header */}
        <div
          className="
            mb-7
            flex
            flex-col
            gap-4
            sm:flex-row
            sm:items-end
            sm:justify-between
          "
        >

          {/* Title */}
          <div>
            <h2
              className="
                font-cairo
                text-[20px]
                font-bold
                text-[#222222]
                sm:text-[24px]
              "
            >
              أطباء متاحون للحجز
            </h2>

            <p
              className="
                mt-1
                font-cairo
                text-[10px]
                font-medium
                text-[#888888]
                sm:text-[12px]
              "
            >
              اختر الطبيب الأنسب لك واحجز موعدك بسهولة
            </p>
          </div>

          {/* All Doctors */}
          <Link
            href="/doctors"
            className="
              flex
              items-center
              gap-1
              font-cairo
              text-[10px]
              sm:text-[15px]
              font-medium
              text-[#0151C4]
              transition-colors
              hover:text-[#33ADA6]
            "
          >
            عرض جميع الأطباء
            <span>←</span>
          </Link>

        </div>

        {/* Doctors */}
        <div
          className="
            grid
            grid-cols-1
            gap-4
            sm:grid-cols-2
            lg:grid-cols-3
          "
        >
          {featuredDoctors.map((doctor) => (
            <DoctorCard
              key={doctor.id}
              doctor={doctor}
            />
          ))}
        </div>

      </div>
    </section>
  );
}