"use client";
import Image from "next/image";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AuthActions } from "@/components/auth/AuthActions";
import { usePathname } from "next/navigation";

const navItems = [
  { title: "الرئيسية", href: "/landing" },
  { title: "التخصصات ", href: "/specialties" },
  { title: "الاطباء", href: "/doctors" },
  { title: "كيف يعمل نبضة؟", href: "/about" },
  { title: "تواصل معنا", href: "/contact" },
];

export default function Navbar() {
  const [mobileMenu, setMobileMenu] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const pathname = usePathname();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 10);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // شاشات الأدمن ليها تصميم لوحدها
  if (pathname.startsWith("/admin")) return null;

  return (
    <header
      dir="rtl"
      className={`
        sticky
        top-0
        z-50
        w-full
        transition-all
        duration-300
        ease-in-out
        ${
          scrolled
            ? "bg-white/90 shadow-[0_2px_16px_rgba(0,0,0,0.07)] backdrop-blur-md"
            : "bg-white shadow-none"
        }
      `}
    >
      <div
        className={`
          mx-auto
          flex
          w-full
          max-w-[1400px]
          items-center
          justify-between
          px-4
          transition-[height]
          duration-300
          ease-in-out
          sm:px-6
          lg:px-10
          xl:px-14
          ${
            scrolled
              ? "h-[56px] md:h-[58px]"
              : "h-[64px] md:h-[68px]"
          }
        `}
      >
        {/* LOGO */}
        <Link href="/landing" className="flex shrink-0 items-center">
          <Image
            src="/logo.svg"
            alt="نبضة"
            width={110}
            height={45}
            priority
            className={`
              h-auto
              transition-all
              duration-300
              ease-in-out
              ${
                scrolled
                  ? "w-[85px] sm:w-[92px] md:w-[96px]"
                  : "w-[95px] sm:w-[105px] md:w-[110px]"
              }
            `}
          />
        </Link>

        {/* DESKTOP NAVIGATION */}
        <nav className="hidden items-center justify-center gap-5 lg:flex xl:gap-8">
          {navItems.map((item) => {
            const isActive =
              pathname === item.href ||
              (item.href !== "/" && pathname.startsWith(`${item.href}/`));

            return (
             <Link
  key={item.href}
  href={item.href}
  aria-current={isActive ? "page" : undefined}
  className={`
    relative
    whitespace-nowrap
    font-cairo
    text-[12px]
    transition-colors
    duration-200
    xl:text-[13px]
    ${
      isActive
        ? "font-bold text-[#0151C4]"
        : "font-medium text-[#555555] hover:text-[#0151C4]"
    }
  `}
>
  {item.title}

  {/* خط العنصر النشط */}
  <span
    aria-hidden="true"
    className={`
      pointer-events-none
      absolute
      -bottom-[7px]
      -inset-x-1
      h-[3px]
      rounded-full
      bg-[#0151C4]/25
      transition-opacity
      duration-300
      ${isActive ? "opacity-100" : "opacity-0"}
    `}
  />
</Link>
            );
          })}
        </nav>

        {/* AUTH ACTIONS */}
        <AuthActions />

        {/* MOBILE BUTTON */}
        <button
          type="button"
          onClick={() => setMobileMenu(!mobileMenu)}
          aria-label="فتح القائمة"
          aria-expanded={mobileMenu}
          className="
            flex
            h-9
            w-9
            items-center
            justify-center
            rounded-md
            bg-[#0151C4]
            lg:hidden
          "
        >
          <div className="flex flex-col gap-[4px]">
            <span
              className={`block h-[2px] w-[19px] rounded-full bg-white transition-all duration-300 ${
                mobileMenu ? "translate-y-[6px] rotate-45" : ""
              }`}
            />
            <span
              className={`block h-[2px] w-[19px] rounded-full bg-white transition-all duration-300 ${
                mobileMenu ? "opacity-0" : ""
              }`}
            />
            <span
              className={`block h-[2px] w-[19px] rounded-full bg-white transition-all duration-300 ${
                mobileMenu ? "-translate-y-[6px] -rotate-45" : ""
              }`}
            />
          </div>
        </button>
      </div>

      {/* MOBILE MENU */}
      <div
        className={`
          overflow-hidden
          border-t
          border-gray-100
          bg-white
          transition-all
          duration-300
          lg:hidden
          ${mobileMenu ? "max-h-[560px] opacity-100" : "max-h-0 opacity-0"}
        `}
      >
        <nav className="mx-auto flex max-w-[1400px] flex-col px-5 py-3">
          {navItems.map((item) => {
            const isActive =
              pathname === item.href ||
              (item.href !== "/" && pathname.startsWith(`${item.href}/`));

            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileMenu(false)}
                aria-current={isActive ? "page" : undefined}
                className={`
                  border-b
                  border-gray-100
                  py-4
                  text-right
                  font-cairo
                  text-sm
                  transition-colors
                  duration-200
                  ${
                    isActive
                      ? "font-bold text-[#0151C4]"
                      : "font-medium text-[#555555] hover:text-[#0151C4]"
                  }
                `}
              >
                {item.title}
              </Link>
            );
          })}

          <AuthActions mobile onNavigate={() => setMobileMenu(false)} />
        </nav>
      </div>
    </header>
  );
}