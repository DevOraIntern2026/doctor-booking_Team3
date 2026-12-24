import { Fragment } from "react";
import { cn } from "@/lib/utils";

const STEPS = ["تفاصيل الحجز", "مراجعة", "تأكيد"];

export function BookingStepper({ current }: { current: 1 | 2 | 3 }) {
  return (
    <ol className="flex w-full items-center gap-3" aria-label="خطوات الحجز">
      {STEPS.map((label, i) => {
        const n = i + 1;
        const reached = n <= current;
        return (
          <Fragment key={label}>
            {i > 0 && (
              <li
                aria-hidden
                className={cn("h-px flex-1", reached ? "bg-[#0151C4]" : "bg-[#BCBCBC]")}
              />
            )}
            <li
              className="flex items-center gap-2.5"
              aria-current={n === current ? "step" : undefined}
            >
              <span
                className={cn(
                  "flex size-[42px] shrink-0 items-center justify-center rounded-full text-[18px] font-bold",
                  reached ? "bg-[#0151C4] text-white" : "bg-[#BCBCBC] text-[#E9E9E9]"
                )}
              >
                {n}
              </span>
              <span
                className={cn(
                  "whitespace-nowrap text-[16px] font-medium",
                  n === current ? "inline" : "hidden sm:inline",
                  reached ? "text-[#0151C4]" : "text-[#BCBCBC]"
                )}
              >
                {label}
              </span>
            </li>
          </Fragment>
        );
      })}
    </ol>
  );
}
