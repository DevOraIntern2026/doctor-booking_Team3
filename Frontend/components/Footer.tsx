import Link from "next/link";
import Image from "next/image";

const footerGroups = [
  {
    title: " المنصة",
    links: [
      { label: "الرئيسية ", href: "/landing" },
      { label: " التخصصات", href: "/specialties" },
      { label: " الاطباء", href: "/doctors" },
      { label: " كيف يعمل نبضة", href: "/about" },

      
      { label: "تواصل معنا", href: "/contact" },
    ],
  },
 
  {
    title: "الدعم ",
    links: [
      { label: "مساعدة", href: "/landing" },
      { label: "مساعد اختيار التخصص ", href: "/questions" },
      { label: "الأطباء ", href: "/doctors" },
    ],
  },
  {
    title: "قانوني",
    links: [
      { label: "سياسة الخصوصية", href: "/privacy" },
      { label: "الشروط و الاحكام", href: "/" }

    ],
  },
];

export default function Footer() {
  return (
    <footer
      dir="rtl"
      className="
        w-full
        bg-[#001C45]
        text-white
      "
    >
      <div
        className="
          mx-auto
          max-w-[1240px]
          px-5
          pb-4
          pt-7
          sm:px-6
          sm:pt-9
          lg:px-8
        "
      >
        {/* Main Footer */}
        <div
          className="
            grid
            grid-cols-2
            gap-x-5
            gap-y-7
            sm:grid-cols-3
            lg:grid-cols-[2fr_1.5fr_1.5fr_0.5fr]
            lg:gap-5
          "
        >
          {/* Brand - Right Side */}
          <div className="col-span-2 sm:col-span-1">
            <Link
              href="/landing"
              aria-label="نبضة - الصفحة الرئيسية"
              className="inline-flex items-center gap-2"
            >
              {/* Logo Symbol */}
           <Image
               src="/logo-footer.svg"
               alt="نبضة"
               width={200}
               height={90}
               priority
               className="h-auto w-[233px] sm:w-[105px] md:w-[200px]"
             />
            </Link>

            <p
              className="
                mt-3
               w-full max-w-[220px] sm:max-w-[260px]
                font-cairo
                
                 text-[12px]
                  md:text-[16px]
                font-medium
                leading-[2]
                text-[#D0D3D9]
              "
            >منصة تربط المرضى بالأطباء المناسبين وتُيسّر تجربة حجز المواعيد الطبية بشكل سهل وموثوق.
            </p>
          </div>

          {/* Footer Link Groups */}
          {footerGroups.map((group) => (
            <div key={group.title}>
              <h2
                className="
                  mb-3
                  font-cairo
                  text-[11px]
                  font-bold
                  text-white
                "
              >
                {group.title}
              </h2>

              <ul className="space-y-2">
                {group.links.map((link) => (
                  <li key={`${group.title}-${link.label}`}>
                    <Link
                      href={link.href}
                      className="
                        inline-block
                        font-cairo
                        text-[10px]
                        font-medium
                        leading-5
                        text-[#D0D3D9]
                        transition-colors
                        duration-200
                        hover:text-white
                      "
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Copyright */}
        <div
          className="
            mt-7
            border-t
            border-white/15
            pt-4
          "
        >
          <div
            className="
              flex
              flex-col
              gap-2
              font-cairo
              text-[9px]
              font-medium
              text-[#B8C7DC]
              sm:flex-row
              sm:items-center
              sm:justify-between
            "
          >
            <p>
              © {new Date().getFullYear()} نبضة. جميع الحقوق محفوظة.
            </p>

            <p>
              صحتك تهمنا، ونحن هنا لمساعدتك.
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
}