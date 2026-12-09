type QuestionHeaderProps = {
  title: string;
  description: string;
  icon?: React.ReactNode;
};

export default function QuestionHeader({
  title,
  description,
  icon,
}: QuestionHeaderProps) {
  return (
    <div className="w-full text-center">

      {icon && (
        <div className="mb-6 flex justify-center">
          {icon}
        </div>
      )}

      <h1
        className="
          font-cairo
          text-[21px]
          font-bold
          leading-[1.8]
          text-[#333333]
          sm:text-[24px]
        "
      >
        {title}
      </h1>

      <p
        className="
          mx-auto
          mt-2
          max-w-[520px]
          font-cairo
          text-[11px]
          font-medium
          leading-[2]
          text-[#858585]
          sm:text-[13px]
        "
      >
        {description}
      </p>

    </div>
  );
}