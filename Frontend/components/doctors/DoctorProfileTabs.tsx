"use client";

import { useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import AuthPromptModal from "@/components/auth/AuthPromptModal";
import { getToken, type ApiReview, type ScheduleDay } from "@/lib/api";

type DoctorProfile = {
  id: string | number;
  name: string;
  specialty: string;
  rating: number;
  price: number;
  available: boolean;
  city?: string;
  image?: string;
};

type TabKey = "about" | "reviews" | "appointments";

type DoctorProfileTabsProps = {
  doctor: DoctorProfile;
  reviews: ApiReview[];
  ratingAverage: number;
  ratingCount: number;
  scheduleDays: ScheduleDay[];
};

const arabicDays = [
  "الأحد",
  "الاثنين",
  "الثلاثاء",
  "الأربعاء",
  "الخميس",
  "الجمعة",
  "السبت",
];

const arabicMonths = [
  "يناير",
  "فبراير",
  "مارس",
  "أبريل",
  "مايو",
  "يونيو",
  "يوليو",
  "أغسطس",
  "سبتمبر",
  "أكتوبر",
  "نوفمبر",
  "ديسمبر",
];

function formatDayLabel(date: string): string {
  const [y, m, d] = date.split("-").map(Number);
  const dayName = arabicDays[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
  return `${dayName} ${d} ${arabicMonths[m - 1]}`;
}

function formatTime(time: string): string {
  return time.replace("AM", "ص").replace("PM", "م");
}

function Stars({ count }: { count: number }) {
  return (
    <div
      dir="ltr"
      className="inline-flex items-center gap-[2px]"
      aria-label={`${count} من 5 نجوم`}
    >
      {Array.from({ length: 5 }, (_, index) => (
        <span
          key={index}
          className={`
            text-[13px]
            leading-none
            ${index < count ? "text-[#FF9500]" : "text-[#D9DDE3]"}
          `}
        >
          ★
        </span>
      ))}
    </div>
  );
}

function InfoSection({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section
      className="
        rounded-[10px]
        border
        border-[#E5EAF0]
        bg-white
        p-4
        sm:p-5
      "
    >
      <h2 className="font-cairo text-[14px] font-bold text-[#292929]">
        {title}
      </h2>

      <div className="mt-3">{children}</div>
    </section>
  );
}

export default function DoctorProfileTabs({
  doctor,
  reviews,
  ratingAverage,
  ratingCount,
  scheduleDays,
}: DoctorProfileTabsProps) {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<TabKey>("about");
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [selectedDay, setSelectedDay] = useState(
    scheduleDays[0]?.date ?? ""
  );
  const [selectedTime, setSelectedTime] = useState("");

  const tabs: { id: TabKey; label: string }[] = [
    { id: "about", label: "نبذة عن الطبيب" },
    { id: "reviews", label: "تقييمات" },
    { id: "appointments", label: "المواعيد المتاحة" },
  ];

  const city = doctor.city || "لم تحدد المحافظة";

  // زرار "احجز موعدك" في الصفحة بيفتح تبويب المواعيد
  useEffect(() => {
    const openAppointments = () => {
      if (window.location.hash !== "#appointments") return;
      setActiveTab("appointments");
      document.getElementById("appointments")?.scrollIntoView({ behavior: "smooth" });
      // نشيل الـ hash عشان الزرار يشتغل تاني
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    };
    openAppointments();
    window.addEventListener("hashchange", openAppointments);
    return () => window.removeEventListener("hashchange", openAppointments);
  }, []);

  const currentDay = scheduleDays.find((day) => day.date === selectedDay);
  const currentSlots = currentDay?.slots ?? [];

  const handleContinue = () => {
    if (!getToken()) {
      setShowAuthModal(true);
      return;
    }
    try {
      sessionStorage.setItem(
        "bookingDraft",
        JSON.stringify({
          doctorId: doctor.id,
          doctorName: doctor.name,
          specialty: doctor.specialty,
          image: doctor.image,
          date: selectedDay,
          time: selectedTime,
          clinic: doctor.city || "العيادة",
          price: doctor.price,
        })
      );
    } catch {}
    router.push("/booking");
  };

  const ratingDistribution = [5, 4, 3, 2, 1].map((stars) => {
    const matching = reviews.filter(
      (review) => Math.round(review.rating) === stars
    ).length;

    return {
      stars,
      percentage: reviews.length
        ? Math.round((matching / reviews.length) * 100)
        : 0,
    };
  });

  return (
    <div id="appointments" dir="rtl" className="min-w-0 scroll-mt-24 space-y-3">
      {/* Animated Tabs */}
      <div className="rounded-[10px] border border-[#E5EAF0] bg-white p-2">
        <div
          role="tablist"
          aria-label="معلومات الطبيب"
          className="relative flex h-[38px] items-stretch"
        >
          <span
            aria-hidden="true"
            className={`
              pointer-events-none
              absolute
              inset-y-0
              right-0
              z-0
              w-1/3
              rounded-[6px]
              bg-[#0151C4]
              transition-transform
              duration-300
              ease-in-out
              ${
                activeTab === "about"
                  ? "translate-x-0"
                  : activeTab === "reviews"
                    ? "-translate-x-full"
                    : "-translate-x-[200%]"
              }
            `}
          />

          {tabs.map((tab) => {
            const isActive = activeTab === tab.id;

            return (
              <button
                key={tab.id}
                id={`tab-${tab.id}`}
                type="button"
                role="tab"
                aria-selected={isActive}
                aria-controls={`panel-${tab.id}`}
                onClick={() => setActiveTab(tab.id)}
                className={`
                  relative
                  z-10
                  flex
                  min-w-0
                  flex-1
                  items-center
                  justify-center
                  rounded-[6px]
                  px-1
                  font-cairo
                  text-[9px]
                  transition-colors
                  duration-200
                  sm:text-[11px]
                  ${
                    isActive
                      ? "font-bold text-white"
                      : "font-medium text-[#777777] hover:text-[#0151C4]"
                  }
                `}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* TAB 1: ABOUT */}
      {activeTab === "about" && (
        <div
          id="panel-about"
          role="tabpanel"
          aria-labelledby="tab-about"
          className="space-y-3"
        >
          <InfoSection title="نبذة">
            <p className="font-cairo text-[10px] font-medium leading-[2.1] text-[#666666] sm:text-[11px]">
              معلومات عن {doctor.name} واختصاصه في {doctor.specialty}. يمكن
              إضافة النبذة المهنية التفصيلية وخبرة الطبيب هنا عند توفر
              بياناته.
            </p>
          </InfoSection>

          <InfoSection title="التعليم والمؤهلات">
            <ul className="space-y-2">
              {[
                "المؤهل العلمي للطبيب",
                "الشهادات والتخصصات المهنية",
                "الدورات والتدريبات المعتمدة",
              ].map((item) => (
                <li
                  key={item}
                  className="
                    flex
                    items-center
                    gap-2
                    font-cairo
                    text-[10px]
                    font-medium
                    leading-5
                    text-[#777777]
                    sm:text-[11px]
                  "
                >
                  <span className="font-bold text-[#0151C4]">✓</span>
                  {item}
                </li>
              ))}
            </ul>
          </InfoSection>

          <InfoSection title="مكان العيادة">
            <div className="flex items-start gap-2">
              <span className="mt-0.5 text-[#0151C4]">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  className="h-4 w-4"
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
              </span>

              <div>
                <p className="font-cairo text-[11px] font-bold text-[#444444]">
                  عنوان العيادة
                </p>

                <p className="mt-1 font-cairo text-[10px] font-medium leading-5 text-[#777777]">
                  {city}
                </p>

                <p className="mt-1 font-cairo text-[9px] font-medium text-[#999999]">
                  يضاف العنوان التفصيلي للعيادة هنا.
                </p>
              </div>
            </div>
          </InfoSection>

          <InfoSection title="سعر الاستشارة">
            <p className="font-cairo text-[12px] font-bold text-[#333333]">
              {doctor.price} جنيه
            </p>
          </InfoSection>
        </div>
      )}

      {/* TAB 2: REVIEWS */}
      {activeTab === "reviews" && (
        <div
          id="panel-reviews"
          role="tabpanel"
          aria-labelledby="tab-reviews"
          className="space-y-3"
        >
          <section
            className="
              rounded-[10px]
              border
              border-[#E5EAF0]
              bg-white
              p-4
              sm:p-5
            "
          >
            <div
              className="
                grid
                grid-cols-1
                items-center
                gap-5
                sm:grid-cols-[125px_minmax(0,1fr)]
              "
            >
              <div className="flex items-center justify-center gap-3 sm:flex-col sm:gap-1">
                <div className="text-center">
                  <h2 className="font-cairo text-[12px] font-bold text-[#292929]">
                    تقييمات المرضى
                  </h2>

                  <p className="mt-2 font-cairo text-[34px] font-bold leading-none text-[#292929]">
                    {ratingAverage.toFixed(1)}
                  </p>
                </div>

                <div className="text-center">
                  <Stars count={Math.round(ratingAverage)} />

                  <p className="mt-1 font-cairo text-[9px] font-medium text-[#999999]">
                    {ratingCount > 0
                      ? `من ${ratingCount} تقييم`
                      : "متوسط التقييم"}
                  </p>
                </div>
              </div>

              <div className="space-y-[8px]">
                {ratingDistribution.map((item) => (
                  <div key={item.stars} className="flex items-center gap-2">
                    <span className="w-[30px] shrink-0 font-cairo text-[9px] font-medium text-[#888888]">
                      {item.percentage}%
                    </span>

                    <div className="h-[5px] min-w-0 flex-1 overflow-hidden rounded-full bg-[#ECEFF2]">
                      <div
                        className="h-full rounded-full bg-[#FF9500]"
                        style={{ width: `${item.percentage}%` }}
                      />
                    </div>

                    <span className="flex w-[27px] shrink-0 items-center justify-end gap-1 font-cairo text-[9px] font-medium text-[#555555]">
                      {item.stars}
                      <span className="text-[10px] text-[#FF9500]">★</span>
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {reviews.length === 0 ? (
            <section
              className="
                rounded-[10px]
                border
                border-dashed
                border-[#DCE3E7]
                bg-white
                px-5
                py-10
                text-center
              "
            >
              <p className="font-cairo text-[12px] font-bold text-[#333333]">
                لا توجد تقييمات بعد
              </p>
              <p className="mt-1 font-cairo text-[10px] font-medium text-[#888888]">
                كن أول من يقيّم هذا الطبيب.
              </p>
            </section>
          ) : (
            reviews.map((review, index) => (
              <article
                key={review._id ?? index}
                className="
                  rounded-[10px]
                  border
                  border-[#E5EAF0]
                  bg-white
                  p-4
                  sm:p-5
                "
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex min-w-0 items-center gap-2">
                    <div
                      className="
                        flex
                        h-[32px]
                        w-[32px]
                        shrink-0
                        items-center
                        justify-center
                        rounded-[7px]
                        bg-[#E8EEFF]
                        text-[#0151C4]
                      "
                    >
                      <svg
                        viewBox="0 0 24 24"
                        fill="none"
                        className="h-[19px] w-[19px]"
                        aria-hidden="true"
                      >
                        <circle
                          cx="12"
                          cy="8"
                          r="3.2"
                          stroke="currentColor"
                          strokeWidth="1.7"
                        />
                        <path
                          d="M5.5 20C5.5 16.4 8.4 14 12 14C15.6 14 18.5 16.4 18.5 20"
                          stroke="currentColor"
                          strokeWidth="1.7"
                          strokeLinecap="round"
                        />
                      </svg>
                    </div>

                    <div>
                      <h3 className="font-cairo text-[11px] font-bold text-[#333333]">
                        {review.name ?? "مريض"}
                      </h3>

                      <p className="mt-0.5 font-cairo text-[9px] font-medium text-[#999999]">
                        {review.createdAt ? review.createdAt.slice(0, 4) : ""}
                      </p>
                    </div>
                  </div>

                  <div className="shrink-0 pt-1">
                    <Stars count={Math.round(review.rating)} />
                  </div>
                </div>

                <p className="mt-3 font-cairo text-[10px] font-medium leading-[2] text-[#666666] sm:text-[11px]">
                  {review.comment}
                </p>
              </article>
            ))
          )}
        </div>
      )}

      {/* TAB 3: APPOINTMENTS */}
      {activeTab === "appointments" && (
        <section
          id="panel-appointments"
          role="tabpanel"
          aria-labelledby="tab-appointments"
          className="
            rounded-[10px]
            border
            border-[#E5EAF0]
            bg-white
            px-3
            py-4
            sm:px-5
            sm:py-5
          "
          dir="rtl"
        >
          <h2 className="mb-4 font-cairo text-[13px] font-bold text-[#292929] sm:text-[14px]">
            المواعيد المتاحة
          </h2>

          {scheduleDays.length === 0 ? (
            <p className="py-6 text-center font-cairo text-[11px] font-medium text-[#888888]">
              لا توجد مواعيد متاحة حالياً.
            </p>
          ) : (
            <>
              {/* Days */}
              <div
                className="flex flex-wrap items-center gap-2"
                aria-label="اختر يوم الموعد"
              >
                {scheduleDays.map((day) => {
                  const isSelected = selectedDay === day.date;

                  return (
                    <button
                      key={day.date}
                      type="button"
                      onClick={() => {
                        setSelectedDay(day.date);
                        setSelectedTime("");
                      }}
                      aria-pressed={isSelected}
                      className={`
                        flex
                        min-h-[29px]
                        flex-1
                        items-center
                        justify-center
                        whitespace-nowrap
                        rounded-[6px]
                        border
                        px-2
                        py-1
                        font-cairo
                        text-[9px]
                        transition-colors
                        duration-200
                        sm:flex-none
                        sm:text-[10px]
                        ${
                          isSelected
                            ? "border-[#39C0B8] bg-[#39C0B8] font-bold text-white"
                            : "border-[#39C0B8] bg-white font-medium text-[#555555] hover:bg-[#E1F6F4]"
                        }
                      `}
                    >
                      {formatDayLabel(day.date)}
                    </button>
                  );
                })}
              </div>

              <div className="my-4 border-t border-[#EDF0F2]" />

              {/* Times */}
              <div
                className="grid grid-cols-3 gap-2 sm:grid-cols-4 lg:grid-cols-5"
                aria-label="الأوقات المتاحة"
              >
                {currentSlots.map((slot) => {
                  const isSelected = selectedTime === slot;

                  return (
                    <button
                      key={slot}
                      type="button"
                      onClick={() => setSelectedTime(slot)}
                      aria-pressed={isSelected}
                      className={`
                        flex
                        min-h-[30px]
                        items-center
                        justify-center
                        rounded-[6px]
                        border
                        px-2
                        py-1
                        font-cairo
                        text-[9px]
                        transition-colors
                        duration-200
                        ${
                          isSelected
                            ? "border-[#0151C4] bg-[#E8EEFF] font-bold text-[#0151C4]"
                            : "border-[#E5E7EB] bg-[#F7F8FA] font-medium text-[#555555] hover:border-[#39C0B8] hover:bg-[#E1F6F4]"
                        }
                      `}
                    >
                      {formatTime(slot)}
                    </button>
                  );
                })}
              </div>

              {/* Selected Appointment */}
              {selectedTime ? (
                <section
                  aria-live="polite"
                  className="
                    mt-4
                    rounded-[9px]
                    border
                    border-[#DCE5EE]
                    bg-[#F0F4F7]
                    p-3
                    sm:p-4
                  "
                >
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div className="min-w-0">
                      <h3 className="font-cairo text-[12px] font-bold text-[#292929]">
                        الموعد المختار
                      </h3>

                      <p className="mt-2 font-cairo text-[11px] font-medium leading-6 text-[#555555]">
                        {formatDayLabel(selectedDay)}
                        {" — "}
                        الساعة {formatTime(selectedTime)}
                      </p>
                    </div>

                    <button
                      type="button"
                      onClick={handleContinue}
                      className="
                        flex
                        min-h-[38px]
                        shrink-0
                        items-center
                        justify-center
                        whitespace-nowrap
                        rounded-[7px]
                        bg-[#39C0B8]
                        px-3
                        font-cairo
                        text-[10px]
                        font-bold
                        text-white
                        transition-colors
                        duration-200
                        hover:bg-[#33ADA6]
                        active:bg-[#2E9A93]
                        sm:px-5
                        sm:text-[11px]
                      "
                    >
                      متابعة الحجز
                    </button>
                  </div>
                </section>
              ) : (
                <p className="mt-4 text-center font-cairo text-[9px] font-medium leading-5 text-[#999999]">
                  اختر موعدًا من الأوقات المتاحة أعلاه
                </p>
              )}
            </>
          )}
        </section>
      )}

      <AuthPromptModal
        isOpen={showAuthModal}
        onClose={() => setShowAuthModal(false)}
      />
    </div>
  );
}
