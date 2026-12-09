export default function QuestionLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <main
      dir="rtl"
      className="
        min-h-[calc(100vh-68px)]
        bg-[#F7FAFC]
        px-4
        py-8
        sm:px-6
        lg:px-8
      "
    >
      <div
        className="
          mx-auto
          flex
          min-h-[calc(100vh-132px)]
          w-full
          max-w-[760px]
          flex-col
          items-center
        "
      >
        {children}
      </div>
    </main>
  );
}