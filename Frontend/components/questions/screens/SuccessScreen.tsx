export default function SuccessScreen() {
  return (
    <main
      dir="rtl"
      className="
        min-h-[calc(100vh-68px)]
        bg-[#F7FAFC]
        px-4
        py-7
        sm:px-6
        lg:px-8
      "
    >
      <div
        className="
          mx-auto
          flex
          w-full
          max-w-[760px]
          flex-col
          items-center
          text-center
        "
      >

        {/* Success Icon */}
        <div
          className="
            mb-6
            flex
            h-[58px]
            w-[58px]
            items-center
            justify-center
            rounded-full
            bg-[#E8F5E7]
          "
        >
          <span
            className="
              font-cairo
              text-[30px]
              font-bold
              text-[#68B85C]
            "
          >
            ✓
          </span>
        </div>

        {/* Title */}
        <h1
          className="
            font-cairo
            text-[20px]
            font-bold
            leading-[1.8]
            text-[#333333]
            sm:text-[23px]
          "
        >
          تم إكمال المعلومات
        </h1>

        {/* Description */}
        <p
          className="
            mt-1
            max-w-[540px]
            font-cairo
            text-[10px]
            font-medium
            leading-[2]
            text-[#858585]
            sm:text-[12px]
          "
        >
          شكرًا لك على الإجابة. أصبحت المعلومات المطلوبة
          جاهزة للخطوة التالية.
        </p>

        {/* Result */}
        <div
          className="
            mt-5
            w-full
            rounded-[7px]
            border
            border-[#E8E8E8]
            bg-white
            px-4
            py-4
            text-right
          "
        >
          <div className="flex items-center justify-between">
  <h2
    className="
      font-cairo
      text-[12px]
      font-bold
      text-[#333333]
    "
  >
    باطنة
  </h2>

  <span
    className="
      rounded-full
      bg-[#E1F6F4]
      px-3
      py-1
      font-cairo
      text-[9px]
      font-medium
      text-[#2E9A93]
    "
  >
    مقترح
  </span>
</div>

          <p
            className="
              mt-1
              font-cairo
              text-[10px]
              font-medium
              leading-[1.9]
              text-[#858585]
            "
          >
            للأعراض العامة، يُنصح بالبدء بطبيب باطنة لتقييم الحالة وتوجيهك.
          </p>
        </div>

        {/* Alert */}
        <div
          className="
            mt-3
            flex
            w-full
            items-start
            gap-3
            rounded-[7px]
            border
            border-[#FFD2A8]
            bg-[#FFF2E4]
            px-3
            py-2.5
            text-right
          "
        >
          <span
            className="
              flex
              h-[16px]
              w-[16px]
              shrink-0
              items-center
              justify-center
              rounded-full
              border
              border-[#F4A04A]
              text-[9px]
              font-bold
              text-[#F4A04A]
            "
          >
            !
          </span>

          <p
            className="
              font-cairo
              text-[9px]
              font-medium
              leading-[1.8]
              text-[#777777]
              sm:text-[10px]
            "
          >
            تنبيه مهم: هذه التوصيات للمساعدة في اختيار التخصص فقط وليست تشخيصًا طبيًا. استشر الطبيب لتقييم حالتك بشكل دقيق.
          </p>
        </div>

        {/* Finish */}
        <button
          type="button"
          className="
            mt-3
            w-full
            rounded-[7px]
         bg-[#39C0B8]
hover:bg-[#33ADA6]
active:bg-[#2E9A93]
            py-[11px]
            font-cairo
            text-[11px]
            font-bold
            text-white
            transition
            hover:bg-[#3D9E99]
          "
        >
          عرض الأطباء
        </button>

        {/* Footer */}
        <button
          type="button"
          className="
            mt-3
            font-cairo
            text-[9px]
            font-medium
            text-[#999999]
          "
        >
          إعادة البحث
        </button>

      </div>
    </main>
  );
}