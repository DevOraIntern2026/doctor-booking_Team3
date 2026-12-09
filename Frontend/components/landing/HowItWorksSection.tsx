
import Link from "next/link";

const steps = [
  {
    number: "1",
    title: "ابحث",
    description: "ابحث عن طبيب أو تخصص يناسب احتياجاتك.",
  },
  {
    number: "2",
    title: "اختر",
    description: "تعرّف على الأطباء واختر الطبيب المناسب لك.",
  },
  {
    number: "3",
    title: "احجز",
    description: "حدد الموعد المناسب لك وأكمل الحجز بسهولة.",
  },
];

export default function HowItWorksSection() {
  return (
    <section
      dir="rtl"
      className="
        w-full
        bg-[#F7FAFC]
        px-4
        py-9
        sm:px-6
        sm:py-12
        lg:px-8
      "
    >
      <div className="mx-auto w-full max-w-[1240px]">

        {/* Section Heading */}
        <header className="mb-7 text-right sm:mb-8">
          <h2
            className="
              font-cairo
              text-[17px]
              font-bold
              leading-7
              text-[#292929]
              sm:text-[20px]
            "
          >
            كيف يعمل نبضة؟
          </h2>

          <p
            className="
              mt-1
              font-cairo
              text-[10px]
              font-medium
              leading-[1.9]
              text-[#888888]
              sm:text-[11px]
            "
          >
            خطوات بسيطة تساعدك في الوصول إلى الطبيب المناسب
            وحجز موعدك بسهولة.
          </p>
        </header>

        {/* Steps Container */}
        <div className="relative">

          {/* Original SVG Connectors */}
          <div
            aria-hidden="true"
            className="
              pointer-events-none
              absolute
              inset-0
              hidden
              md:block
            "
          >
            {/* Connector between step 1 and step 2 */}
            <img
              src="/images/line.svg"
              alt=""
              className="
                absolute
                left-[66.6667%]
                top-[15px]
                h-auto
                w-[200px]
                max-w-none
                -translate-x-1/2
                -translate-y-1/2
              "
            />

            {/* Connector between step 2 and step 3 */}
            <img
              src="/images/line.svg"
              alt=""
              className="
                absolute
                left-[33.3333%]
               top-[15px]
                h-auto
                w-[200px]
                max-w-none
                -translate-x-1/2
                -translate-y-1/2
              "
            />
          </div>

          {/* Steps */}
          <div
            className="
              grid
              grid-cols-1
              gap-6
              md:grid-cols-3
              md:gap-5
            "
          >
            {steps.map((step) => (
              <article
                key={step.number}
                className="
                  relative
                  z-10
                  flex
                  flex-col
                  items-center
                  text-center
                "
              >
                {/* Number Badge */}
                <div
                  className="
                    flex
                    h-[32px]
                    w-[32px]
                    items-center
                    justify-center
                    rounded-[7px]
                    border
                    border-[#DFE9FA]
                    bg-[#E8EEFF]
                    font-cairo
                    text-[11px]
                    font-bold
                    text-[#0151C4]
                  "
                >
                  {step.number}
                </div>

                {/* Step Title */}
                <h3
                  className="
                    mt-2
                    font-cairo
                    text-[12px]
                    font-bold
                    leading-6
                    text-[#292929]
                    sm:text-[13px]
                  "
                >
                  {step.title}
                </h3>

                {/* Step Description */}
                <p
                  className="
                    mt-1
                    max-w-[250px]
                    font-cairo
                    text-[9px]
                    font-medium
                    leading-[1.9]
                    text-[#888888]
                    sm:text-[10px]
                  "
                >
                  {step.description}
                </p>
              </article>
            ))}
          </div>
        </div>

        {/* Call To Action */}
        <div className="mt-6 flex justify-center sm:mt-7">
          <Link
            href="/doctors"
            className="
              inline-flex
              min-h-[38px]
              items-center
              justify-center
              rounded-[8px]
              bg-[#0151C4]
              px-12
              py-2
              font-cairo
              text-[10px]
              font-bold
              text-white
              transition-colors
              duration-200
              hover:bg-[#0145AA]
              active:bg-[#003A91]
              sm:text-[11px]
            "
          >احجز موعدك الأن
          </Link>
        </div>

      </div>
    </section>
  );
}
