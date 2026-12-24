"use client";

import { FormEvent, ReactNode, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CalendarPlus, Clock, Info, MapPin, Search, User } from "lucide-react";
import { getToken } from "@/lib/api";
import {
  Appointment,
  AuthError,
  formatDate,
  formatTime,
  getMyAppointments,
} from "@/lib/appointments";

type Props = { guest: ReactNode; specialties: ReactNode; doctors: ReactNode };

// الزائر يشوف صفحة الهبوط، والمسجل دخوله يشوف الرئيسية الخاصة بيه
export default function HomeSwitch({ guest, specialties, doctors }: Props) {
  const router = useRouter();
  const [loggedIn, setLoggedIn] = useState(false);
  const [name, setName] = useState("");
  const [query, setQuery] = useState("");
  const [next, setNext] = useState<Appointment | null>(null);
  const [status, setStatus] = useState<"loading" | "done" | "error">("loading");

  useEffect(() => {
    if (!getToken()) return;
    setLoggedIn(true);
    try {
      setName(JSON.parse(localStorage.getItem("user") ?? "{}").full_name ?? "");
    } catch {}
    getMyAppointments("upcoming")
      .then((res) => {
        setNext(res.data[0] ?? null);
        setStatus("done");
      })
      .catch((err) => {
        if (!(err instanceof AuthError)) return setStatus("error");
        try {
          localStorage.removeItem("token");
          localStorage.removeItem("user");
        } catch {}
        setLoggedIn(false);
      });
  }, []);

  if (!loggedIn) return <>{guest}</>;

  const search = (e: FormEvent) => {
    e.preventDefault();
    const q = query.trim();
    router.push(q ? `/doctors?q=${encodeURIComponent(q)}` : "/doctors");
  };
  const d = next?.doctor;

  return (
    <main dir="rtl" className="min-h-screen bg-[#F7FAFC] font-cairo">
      <div className="mx-auto flex w-full max-w-[1240px] flex-col gap-6 px-4 pt-6 sm:px-6 lg:px-8">
        <div>
          <h1 className="text-[22px] font-bold text-[#262626]">أهلًا، {name} 👋</h1>
          <p className="text-[14px] text-[#667085]">إيه اللي محتاجه النهارده؟</p>
        </div>

        <form onSubmit={search} className="flex items-center gap-3 rounded-2xl border border-[#D9E2EC] bg-white p-3">
          <Search className="size-5 text-[#667085]" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="ابحث عن طبيب أو تخصص..."
            aria-label="ابحث عن طبيب أو تخصص"
            className="h-10 min-w-0 flex-1 bg-transparent outline-none"
          />
          <button type="submit" className="h-10 rounded-lg bg-[#0151C4] px-5 text-white">بحث</button>
        </form>

        <section>
          <h2 className="mb-3 text-[20px] font-bold text-[#262626]">موعدك القادم</h2>
          {next ? (
            <div className="overflow-hidden rounded-2xl border border-[#D9E2EC] bg-white">
              <p className="bg-[#E6EEF9] px-4 py-3 text-[14px] text-[#0151C4]">موعد مؤكد</p>
              <div className="flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
                <div className="flex size-24 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-[#E6EEF9]">
                  {d?.image ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={d.image} alt="" className="size-full object-cover object-top" />
                  ) : (
                    <User className="size-8 text-[#667085]" />
                  )}
                </div>
                <div className="flex flex-1 flex-col gap-2">
                  <p className="font-bold text-[#262626]">{d?.full_name}</p>
                  <p className="text-[14px] text-[#262626]">{d?.title ?? d?.speciality}</p>
                  <div className="flex flex-wrap gap-4 text-[13px] text-[#667085]">
                    <span className="flex items-center gap-1">
                      <CalendarPlus className="size-4" />
                      {formatDate(next.appointment_date)}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="size-4" />
                      {formatTime(next.appointment_time)}
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="size-4" />
                      {[d?.area, d?.governorate].filter(Boolean).join("، ")}
                    </span>
                  </div>
                </div>
                <Link href={`/appointments/${next.id}`} className="flex h-10 items-center justify-center rounded-lg border border-[#0151C4] px-4 text-[#0151C4]">
                  عرض التفاصيل
                </Link>
              </div>
            </div>
          ) : (
            <p className="rounded-2xl border border-[#D9E2EC] bg-white p-5 text-[#667085]">
              {status === "loading" && "جارٍ التحميل..."}
              {status === "error" && "تعذر تحميل موعدك القادم"}
              {status === "done" && (
                <>
                  لا توجد مواعيد قادمة.{" "}
                  <Link href="/doctors" className="font-bold text-[#0151C4]">احجز موعدًا</Link>
                </>
              )}
            </p>
          )}
        </section>
      </div>

      {specialties}

      <div className="mx-auto w-full max-w-[1240px] px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3 rounded-2xl border border-[#33ADA6] bg-[#E1F6F4] p-4">
          <Info className="size-5 shrink-0 text-[#2B908A]" />
          <div className="flex-1">
            <p className="font-bold text-[#262626]">مش عارف أنهي تخصص مناسب ليك؟</p>
            <p className="text-[13px] text-[#667085]">اكتب الأعراض وسيساعدك المساعد في اختيار التخصص.</p>
          </div>
          <Link href="/questions" className="rounded-lg bg-[#33ADA6] px-5 py-2 text-white">جرب</Link>
        </div>
      </div>

      {doctors}
    </main>
  );
}
