
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { doctors } from "@/data/doctors";
import DoctorProfileTabs from "@/components/doctors/DoctorProfileTabs";
type Doctor = (typeof doctors)[number] & {
  city?: string;
};

type DoctorPageProps = {
  params: Promise<{ id: string }>;
};

function LocationIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      className="h-4 w-4 shrink-0"
      aria-hidden="true"
    >
      <path
        d="M12 21C15.5 17.2 18 14.1 18 10.5C18 7.2 15.3 4.5 12 4.5C8.7 4.5 6 7.2 6 10.5C6 14.1 8.5 17.2 12 21Z"
        stroke="currentColor"
        strokeWidth="1.7"
      />
      <circle
        cx="12"
        cy="10.5"
        r="2.2"
        stroke="currentColor"
        strokeWidth="1.7"
      />
    </svg>
  );
}

function ClockIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      className="h-4 w-4 shrink-0"
      aria-hidden="true"
    >
      <circle
        cx="12"
        cy="12"
        r="9"
        stroke="currentColor"
        strokeWidth="1.7"
      />
      <path
        d="M12 7V12L15 14"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export default async function DoctorProfilePage({
  params,
}: DoctorPageProps) {
  const { id } = await params;

  const doctorList = doctors as Doctor[];

  const doctor = doctorList.find(
    (item) => String(item.id) === id
  );

  if (!doctor) {
    notFound();
  }

  const city = doctor.city || "لم تحدد المحافظة";

  return (
    <main
      dir="rtl"
      className="
        min-h-screen
        bg-[#F7FAFC]
        px-3
        py-5
        sm:px-5
        sm:py-7
        lg:px-8
      "
    >
      <div className="mx-auto max-w-[1240px]">

        {/* Breadcrumb */}
        <nav aria-label="مسار التنقل" className="mb-4">
          <ol
            className="
              flex
              flex-wrap
              items-center
              gap-2
              font-cairo
              text-[10px]
              font-medium
              sm:text-[11px]
            "
          >
            <li>
              <Link
                href="/landing"
                className="text-[#888888] transition-colors hover:text-[#0151C4]"
              >
                الرئيسية
              </Link>
            </li>

            <li aria-hidden="true" className="text-[#AAAAAA]">
              ›
            </li>

            <li>
              <Link
                href="/doctors"
                className="text-[#888888] transition-colors hover:text-[#0151C4]"
              >
                الأطباء
              </Link>
            </li>

            <li aria-hidden="true" className="text-[#AAAAAA]">
              ›
            </li>

            <li
              aria-current="page"
              className="font-bold text-[#555555]"
            >
              {doctor.name}
            </li>
          </ol>
        </nav>

        {/* Main Content + Booking Sidebar */}
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start">

          {/* Main Column */}
          <div className="min-w-0 flex-1 space-y-3">

            {/* Doctor Summary */}
            <section
              className="
                rounded-[10px]
                border
                border-[#E5EAF0]
                bg-white
                p-3
                sm:p-4
              "
            >
              <div className="flex items-center gap-3">

                {/* Doctor Image */}
                <div
                  className="
                    relative
                    h-[64px]
                    w-[64px]
                    shrink-0
                    overflow-hidden
                    rounded-[8px]
                    bg-[#E8F1F0]
                    sm:h-[76px]
                    sm:w-[76px]
                  "
                >
                  <Image
                    src={doctor.image}
                    alt={doctor.name}
                    fill
                    priority
                    sizes="76px"
                    className="object-cover object-top"
                  />
                </div>

                {/* Doctor Information */}
                <div className="min-w-0 flex-1">
                  <h1
                    className="
                      font-cairo
                      text-[13px]
                      font-bold
                      leading-6
                      text-[#252525]
                      sm:text-[15px]
                    "
                  >
                    {doctor.name}
                  </h1>

                  <p className="mt-0.5 font-cairo text-[10px] font-medium text-[#777777] sm:text-[11px]">
                    {doctor.specialty}
                  </p>

                  <div className="mt-2 flex flex-wrap items-center gap-2 font-cairo text-[9px] font-medium text-[#777777]">
                    <span className="inline-flex items-center gap-1">
                      <span className="text-[#F59E0B]">★</span>
                      <span className="font-bold text-[#444444]">
                        {doctor.rating}
                      </span>
                      <span>تقييم المرضى</span>
                    </span>

                    <span className="text-[#D5D5D5]">|</span>

                    <span className="inline-flex items-center gap-1">
                      <LocationIcon />
                      {city}
                    </span>
                  </div>
                </div>
              </div>
            </section>

            {/* All tab content is managed by this component */}
            <DoctorProfileTabs doctor={doctor} />
          </div>

          {/* Booking Sidebar */}
          <aside
            className="
              w-full
              shrink-0
              lg:sticky
              lg:top-24
              lg:w-[225px]
              xl:w-[260px]
            "
          >
            <div className="overflow-hidden rounded-[10px] border border-[#E5EAF0] bg-white">

              {/* Price + Availability */}
              <div className="p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-cairo text-[11px] font-medium text-[#777777]">
                      سعر الاستشارة
                    </p>

                    <p className="mt-1 font-cairo text-[17px] font-bold text-[#292929]">
                      {doctor.price} جنيه
                    </p>
                  </div>

                  {doctor.available && (
                    <span
                      className="
                        inline-flex
                        shrink-0
                        items-center
                        gap-1
                        rounded-full
                        bg-[#E1F6F4]
                        px-2
                        py-1
                        font-cairo
                        text-[8px]
                        font-medium
                        text-[#2E9A93]
                      "
                    >
                      <span className="h-1.5 w-1.5 rounded-full bg-[#39C0B8]" />
                      متاح اليوم
                    </span>
                  )}
                </div>

                <div className="mt-4 space-y-3 border-t border-[#EDF0F2] pt-3">
                  <div className="flex items-center gap-2 font-cairo text-[9px] font-medium text-[#777777]">
                    <ClockIcon />
                    المواعيد حسب جدول الطبيب
                  </div>

                  <div className="flex items-center gap-2 font-cairo text-[9px] font-medium text-[#777777]">
                    <LocationIcon />
                    {city}
                  </div>
                </div>

                <Link
                  href={`/doctors/${doctor.id}/booking`}
                  className="
                    mt-5
                    flex
                    min-h-[40px]
                    w-full
                    items-center
                    justify-center
                    rounded-[7px]
                    bg-[#244CB5]
                    px-3
                    font-cairo
                    text-[11px]
                    font-bold
                    text-white
                    transition-colors
                    duration-200
                    hover:bg-[#1F419F]
                    active:bg-[#183783]
                  "
                >
                  احجز موعدك
                </Link>

                <p className="mt-2 text-center font-cairo text-[9px] font-medium leading-5 text-[#999999]">
                  تأكد من المواعيد المتاحة قبل إتمام الحجز.
                </p>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </main>
  );
}