
"use client";

import { useState, type FormEvent } from "react";
import { Mail, Phone, Send, CheckCircle2 } from "lucide-react";

export default function ContactSection() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [submitted, setSubmitted] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!email.trim() || !message.trim()) return;

    // واجهة تجريبية فقط؛ اربطيها لاحقًا بالـ API لإرسال الرسائل فعليًا.
    setSubmitted(true);
  }

  return (
    <section
      dir="ltr"
      aria-labelledby="contact-title"
      className="relative w-full overflow-hidden bg-[#F7FAFC] px-4 py-12 sm:px-6 sm:py-16 lg:px-8 lg:py-20"
    >
      {/* لمسات لونية خفيفة في الخلفية */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 left-[-100px] h-64 w-64 rounded-full bg-[#E1F6F4]/60 blur-3xl"
      />

      <div className="relative mx-auto w-full max-w-[760px]">
        {/* العنوان */}
        <header className="mb-7 text-center sm:mb-9">
          {/* <span className="mb-2 inline-flex items-center rounded-full bg-[#E1F6F4] px-3 py-1 font-cairo text-[10px] font-bold text-[#2E9A93] sm:text-xs">
            نحن هنا لمساعدتك
          </span> */}

          <h2
            id="contact-title"
            className="font-cairo text-xl font-bold leading-relaxed text-[#262626] sm:text-2xl lg:text-[28px]"
          >
            محتاج مساعدة أو عندك استفسار؟
          </h2>

          <p className="mx-auto mt-2 max-w-[480px] font-cairo text-xs font-medium leading-7 text-[#667085] sm:text-sm">
           تواصل مع فريق نبضة، وإحنا هنساعدك.
          </p>
        </header>

        {/* وسائل التواصل */}
        <div className="mb-5 grid grid-cols-1 gap-3 sm:mb-6 sm:grid-cols-2 sm:gap-4">
          <a
            href="mailto:support@nabdah.com"
            className="group flex min-h-[58px] items-center gap-3 rounded-xl border border-[#E7EDF3] bg-white px-4 py-3 shadow-[0_3px_14px_rgba(30,60,90,0.035)] transition duration-200 hover:-translate-y-0.5 hover:border-[#B8E4E0] hover:shadow-md sm:min-h-[66px] sm:px-3"
          >
            
            <span className="flex h-10 w-10 shrink-2 items-center justify-center rounded-lg bg-[#EAF2FF] text-[#0151C4] transition-colors group-hover:bg-[#DDE9FF]">
              <Mail size={19} strokeWidth={1.8} />
            </span>

            <span className="min-w-0 flex-0">
              {/* <span className="block font-cairo text-[10px] font-medium text-[#8793A1] sm:text-xs">
                راسلنا عبر البريد الإلكتروني
              </span> */}
              <span dir="ltr" className="mt-1 contents truncate text-right font-cairo text-xs font-bold text-[#263445] sm:text-sm">
                support@nabdah.com
              </span>
            </span>
          </a>

          <a
            href="tel:+201065268336" dir="rtl"
            className="group  flex min-h-[58px] items-center gap-3 rounded-xl border border-[#E7EDF3] bg-white px-4 py-3 shadow-[0_3px_14px_rgba(30,60,90,0.035)] transition duration-200 hover:-translate-y-0.5 hover:border-[#B8E4E0] hover:shadow-md sm:min-h-[66px] sm:px-5"
          >

             <span className="min-w-0 flex-1">
              {/* <span className="block font-cairo text-[10px] font-medium text-[#8793A1] sm:text-xs">
                تواصل معنا هاتفيًا
              </span> */}
              <span dir="ltr" className="mt-1 block text-left font-cairo text-xs font-bold text-[#263445] sm:text-sm">
                +20 1065268336
              </span>
            </span>
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#E1F6F4] text-[#2E9A93] transition-colors group-hover:bg-[#D2F0ED]">
              <Phone size={19} strokeWidth={1.8} />
            </span>

           
          </a>
        </div>

        {/* نموذج التواصل */}
        <div className="rounded-2xl border border-[#E8EEF4] bg-white p-4 shadow-[0_8px_30px_rgba(30,60,90,0.045)] sm:p-6 lg:p-7">
          {submitted ? (
            <div
              role="status"
              className="flex min-h-[170px] flex-col items-center justify-center text-center"
            >
              <CheckCircle2 size={38} className="text-[#2E9A93]" />
              <h3 className="mt-3 font-cairo text-base font-bold text-[#263445]">
                تم تجهيز رسالتك بنجاح
              </h3>
              <p className="mt-2 font-cairo text-xs font-medium leading-6 text-[#8793A1]">
                هذه واجهة تجريبية؛ لم تُرسل الرسالة إلى الخادم بعد.
              </p>
              <button
                type="button"
                onClick={() => setSubmitted(false)}
                className="mt-4 font-cairo text-xs font-bold text-[#0151C4] hover:underline"
              >
                كتابة رسالة أخرى
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4 sm:space-y-5">
             

              <div>
               

                <textarea
                dir="rtl"
                  id="contact-message"
                  name="message"
                  required
                  rows={4}
                  value={message}
                  onChange={(event) => setMessage(event.target.value)}
                  placeholder="اكتب استفسارك أو رسالتك هنا..."
                  className="min-h-[110px] w-full resize-y rounded-lg border border-[#E3EAF1] bg-white px-3.5 py-3 font-cairo text-xs font-medium leading-7 text-[#263445] outline-none transition placeholder:text-[#A6B0BB] focus:border-[#39C0B8] focus:ring-4 focus:ring-[#39C0B8]/10 sm:min-h-[125px] sm:text-sm"
                />
              </div>

              <div className="flex justify-start">
                <button
                  type="submit"
                  className="inline-flex min-h-10 items-center justify-center gap-2 rounded-lg bg-[#0151C4] px-6 py-2.5 font-cairo text-xs font-bold text-white shadow-sm transition duration-200 hover:bg-[#0145AA] active:scale-[0.98] sm:min-h-11 sm:px-8 sm:text-sm"
                >
                  <Send size={15} />
                  إرسال الرسالة
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </section>
  );
}
