
import Link from "next/link";
import SpecialtyCard from "./SpecialtyCard";
import { specialties } from "@/data/specialties";

export default function SpecialtiesSection() {
  const featuredSpecialties = specialties.slice(0, 7);

  return (
    <section
      dir="rtl"
      className="
        w-full
        bg-[#F7FAFC]
        px-4
        py-8
        sm:px-6
        sm:py-10
        lg:px-8
      "
    >
      <div className="mx-auto w-full max-w-[1240px]">

        {/* Section Heading */}
        <div
          className="
            mb-5
            flex
            items-start
            justify-between
            gap-4
          "
        >
          {/* Title and Description - Right */}
          <div className="min-w-0">
            <h2
              className="
                font-cairo
                text-[16px]
                font-bold
                leading-7
                text-[#292929]
                sm:text-[19px]
              "
            >
              تخصصات شائعة
            </h2>

            <p
              className="
                mt-1
                max-w-[440px]
                font-cairo
                text-[10px]
                font-medium
                leading-[1.8]
                text-[#888888]
                sm:text-[11px]
              "
            >
              اكتشف التخصصات الطبية واحصل على الرعاية المناسبة
              لاحتياجاتك الصحية.
            </p>
          </div>
          

          {/* View All - Far Left */}
          <Link
            href="/specialties"
            className="
              mt-1
              inline-flex
              shrink-0
              items-center
              gap-1
              whitespace-nowrap
              font-cairo
              text-[9px]
              font-medium
              text-[#0151C4]
              transition-colors
              duration-200
              hover:text-[#33ADA6]
              sm:text-[15px]
            "
          >
            عرض جميع التخصصات
            <span aria-hidden="true">←</span>
          </Link>
        </div>

        {/* Specialty Cards - Below the Text */}
        <div
          className="
            grid
            grid-cols-2
            gap-2
            sm:grid-cols-4
            lg:grid-cols-7
            lg:gap-3
          "
        >
          {featuredSpecialties.map((specialty) => (
            <SpecialtyCard
              key={specialty.slug}
              specialty={specialty}
            />
          ))}
        </div>

      </div>
    </section>
  );
}
