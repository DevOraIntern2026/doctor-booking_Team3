
import Image from "next/image";
import Link from "next/link";
import type { Specialty } from "@/data/specialties";

type SpecialtyCardProps = {
  specialty: Specialty;
};

export default function SpecialtyCard({
  specialty,
}: SpecialtyCardProps) {
  return (
    <Link
      href={`/doctors?specialty=${encodeURIComponent(
        specialty.name
      )}`}
      aria-label={`عرض الأطباء في تخصص ${specialty.name}`}
      className="
        group
        flex
        min-h-[145px]
        w-full
        flex-col
        items-center
        justify-center
        gap-3
        rounded-[10px]
        border
        border-[#E5EAF0]
        bg-white
        px-2
        py-4
        text-center
        transition-all
        duration-200
        hover:-translate-y-1
        hover:border-[#39C0B8]
        hover:shadow-[0_4px_14px_rgba(0,0,0,0.05)]
        focus-visible:outline-none
        focus-visible:ring-2
        focus-visible:ring-[#0151C4]
        sm:min-h-[155px]
        sm:gap-3
        lg:min-h-[165px]
      "
    >
      {/* Large Centered Specialty Image */}
      <div
        className="
          relative
          flex
          h-[76px]
          w-[76px]
          shrink-0
          items-center
          justify-center
          transition-transform
          duration-200
          group-hover:scale-110
          sm:h-[84px]
          sm:w-[84px]
          lg:h-[66px]
          lg:w-[66px]
        "
      >
        <Image
          src={specialty.image}
          alt={specialty.name}
          width={66}
          height={66}
          sizes="(max-width: 640px) 76px, (max-width: 1024px) 84px, 92px"
          className="
            h-full
            w-full
            object-contain
          "
        />
      </div>

      {/* Specialty Name Under Image */}
      <h3
        className="
          font-cairo
          text-[11px]
          font-bold
          leading-5
          text-[#333333]
          transition-colors
          duration-200
          group-hover:text-[#0151C4]
          sm:text-[12px]
        "
      >
        {specialty.name}
      </h3>
    </Link>
  );
}
