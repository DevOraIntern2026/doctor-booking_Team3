type QuestionActionsProps = {
  buttonText: string;
  footerText?: string;
  onClick: () => void;
};

export default function QuestionActions({
  buttonText,
  footerText,
  onClick,
}: QuestionActionsProps) {
  return (
    <div className="w-full">

      <button
        type="button"
        onClick={onClick}
        className="
          w-full
          rounded-[7px]
          bg-[#48AEA9]
          py-3
          font-cairo
          text-[12px]
          font-bold
          text-white
          transition
          hover:bg-[#3D9E99]
          active:scale-[0.99]
        "
      >
        {buttonText}
      </button>

      {footerText && (
        <button
          type="button"
          className="
            mt-3
            w-full
            font-cairo
            text-[10px]
            font-medium
            text-[#999999]
            transition
            hover:text-[#48AEA9]
          "
        >
          {footerText}
        </button>
      )}

    </div>
  );
}