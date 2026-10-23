
import Image from "next/image";

function AppleLogo() {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="h-[17px] w-[17px] shrink-0 fill-current sm:h-5 sm:w-5"
    >
      <path d="M16.6 12.8c0-2.1 1.7-3.1 1.8-3.2-1-1.4-2.5-1.6-3-1.7-1.3-.1-2.6.8-3.3.8-.7 0-1.8-.8-2.9-.8-1.5 0-2.9.9-3.7 2.2-1.6 2.8-.4 6.8 1.1 9 .7 1.1 1.6 2.3 2.8 2.2 1.1 0 1.6-.7 3-.7s1.9.7 3.1.7c1.2 0 2-.9 2.8-2.1.9-1.2 1.2-2.5 1.2-2.6-.1 0-2.9-1.1-2.9-3.8ZM14.5 6.5c.6-.8 1-1.8.9-2.9-1 .1-2.1.7-2.8 1.5-.6.7-1.1 1.8-1 2.8 1.1.1 2.2-.5 2.9-1.4Z" />
    </svg>
  );
}

function GooglePlayLogo() {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="h-[17px] w-[17px] shrink-0 sm:h-5 sm:w-5"
    >
      <path fill="#32BBFF" d="M3 2.2 14 12 3 21.8c-.4-.3-.6-.8-.6-1.5V3.7c0-.7.2-1.2.6-1.5Z" />
      <path fill="#32D74B" d="m3 2.2 13 6.9-2 2.9L3 2.2Z" />
      <path fill="#FFCE00" d="m14 12 2-2.9 4.7 2.5c.8.4.8 1.4 0 1.8L16 16l-2-4Z" />
      <path fill="#F43F5E" d="m3 21.8 13-6.9-2-2.9L3 21.8Z" />
    </svg>
  );
}

type StoreBadgeProps = {
  store: "apple" | "google";
};

function StoreBadge({ store }: StoreBadgeProps) {
  const isApple = store === "apple";

  return (
    <a
      href={isApple ? "https://apps.apple.com/" : "https://play.google.com/store/apps"}
      target="_blank"
      rel="noreferrer"
      aria-label={isApple ? "Download on the App Store" : "Get it on Google Play"}
      className="inline-flex h-[31px] min-w-[88px] flex-row-reverse items-center justify-center gap-1.5 rounded-[5px] border border-white/20 bg-black px-2 text-white transition-transform duration-200 hover:-translate-y-0.5 hover:bg-[#191919] active:translate-y-0 sm:h-[35px] sm:min-w-[106px] sm:gap-2 sm:px-2.5"
    >
      {isApple ? <AppleLogo /> : <GooglePlayLogo />}

      <span className="flex flex-col text-left leading-[1.05]">
        <span className="text-[5.5px] font-medium sm:text-[6.5px]">
          {isApple ? "Download on the" : "GET IT ON"}
        </span>

        <span className="mt-0.5 whitespace-nowrap text-[9px] font-bold sm:text-[10px]">
          {isApple ? "App Store" : "Google Play"}
        </span>
      </span>
    </a>
  );
}

export default function AppDownloadSection() {
  return (
    <section
      dir="rtl"
      aria-labelledby="app-download-title"
      className="relative isolate w-full overflow-hidden bg-white"
    >
     {/* اللون الأساسي في المنتصف */}
<div aria-hidden="true" className="absolute inset-0 bg-[#F7FAFC]" />

{/* أزرق الطرف الأيسر: يبهت أفقياً، ويخف نحو الأسفل */}
<div
  aria-hidden="true"
  className="absolute inset-0"
  style={{
    background:
      "linear-gradient(90deg, rgba(180,211,228,1) 0%, rgba(180,211,228,0.76) 8%, rgba(180,211,228,0.6) 11%, rgba(180,211,228,0.25) 16%, rgba(180,211,228,0) 22%)",
    WebkitMaskImage:
      "linear-gradient(180deg, rgba(0,0,0,0.9) 0%, #000 22%, #000 50%, rgba(0,0,0,0.73) 79%, rgba(0,0,0,0.4) 95%)",
    maskImage:
      "linear-gradient(180deg, rgba(0,0,0,0.9) 0%, #000 22%, #000 50%, rgba(0,0,0,0.73) 79%, rgba(0,0,0,0.4) 95%)",
  }}
/>

{/* أزرق الطرف الأيمن: يبهت أفقياً، ويختفي نحو الأسفل */}
<div
  aria-hidden="true"
  className="absolute inset-0"
  style={{
    background:
      "linear-gradient(270deg, rgba(178,209,227,1) 0%, rgba(178,209,227,0.9) 4%, rgba(178,209,227,0.76) 9%, rgba(178,209,227,0.55) 13%, rgba(178,209,227,0.2) 18.5%, rgba(178,209,227,0) 24%)",
    WebkitMaskImage:
      "linear-gradient(180deg, #000 0%, rgba(0,0,0,0.95) 22%, rgba(0,0,0,0.46) 50%, rgba(0,0,0,0.09) 79%, rgba(0,0,0,0) 90%)",
    maskImage:
      "linear-gradient(180deg, #000 0%, rgba(0,0,0,0.95) 22%, rgba(0,0,0,0.46) 50%, rgba(0,0,0,0.09) 79%, rgba(0,0,0,0) 90%)",
  }}
/>

      <div className="relative mx-auto flex min-h-[145px] w-full max-w-[1240px] items-center px-4 py-16 sm:min-h-[225px] sm:px-7 lg:min-h-[250px] lg:px-8">
        {/* الهاتف: صورة مستقلة، ميلان خفيف، وقصّ عند حافة القسم */}
       <div
  aria-hidden="true"
  className="pointer-events-none absolute bottom-[-15px] left-[13%] z-0 sm:left-[12%] lg:left-[17%]"
>
  <Image
    src="/images/mockp-2.png"
    alt=""
    width={500}
    height={1000}
    priority
    sizes="(max-width: 640px) 88px, (max-width: 1024px) 140px, 210px"
    className="h-auto w-[clamp(80px,16vw,210px)] max-w-none -rotate-[6deg] origin-bottom-left drop-shadow-[0_10px_18px_rgba(40,85,115,0.14)]"
  />
</div>

        {/* النص والمتاجر */}
        <div className="relative z-10 ml-auto w-[65%] max-w-[700px] text-right sm:w-[60%] lg:w-[57%]">
          <h2
            id="app-download-title"
            className="font-cairo text-[11px] font-bold leading-[1.8] text-[#273746] sm:text-[14px] lg:text-[16px]"
          >
            حمّل تطبيق نبضة وتواصل مع طبيبك من أي مكان
          </h2>

          <p className="mt-1 max-w-[460px] font-cairo text-[8px] font-medium leading-[1.9] text-[#8795A1] sm:text-[10px] lg:text-[11px]">
            احجز موعدك بسهولة، وتابع رحلتك الصحية أينما كنت.
          </p>

          <div className="mt-2.5 flex flex-row flex-wrap items-center justify-start gap-1.5 sm:mt-3 sm:gap-2">
            <StoreBadge store="apple" />
            <StoreBadge store="google" />
          </div>
        </div>
      </div>
    </section>
  );
}
