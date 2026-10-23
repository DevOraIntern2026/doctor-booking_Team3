type QuestionAlertProps = {
  children: React.ReactNode;
};

export default function QuestionAlert({
  children,
}: QuestionAlertProps) {
  return (
    <div
      className="
        flex
        w-full
        items-start
        gap-3
        rounded-[8px]
        border
        border-[#FFD2A8]
        bg-[#FFF2E4]
        px-4
        py-3
      "
    >
      <span
        className="
          flex
          h-[17px]
          w-[17px]
          shrink-0
          items-center
          justify-center
          rounded-full
          border
          border-[#F5A04A]
          text-[10px]
          font-bold
          text-[#F5A04A]
        "
      >
        !
      </span>

      <p
        className="
          font-cairo
          text-[10px]
          font-medium
          leading-[1.8]
          text-[#777777]
        "
      >
        {children}
      </p>
    </div>
  );
}