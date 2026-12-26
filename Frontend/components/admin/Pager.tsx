export function Pager({
  page,
  totalPages,
  onChange,
}: {
  page: number;
  totalPages: number;
  onChange: (page: number) => void;
}) {
  if (totalPages <= 1) return null;
  const btn =
    "h-10 rounded-lg border border-[#D9E2EC] bg-white px-4 text-[14px] text-[#667085] hover:bg-[#F7FAFC] disabled:opacity-50";
  return (
    <div className="flex items-center justify-center gap-3">
      <button type="button" className={btn} disabled={page <= 1} onClick={() => onChange(page - 1)}>
        السابق
      </button>
      <span className="text-[14px] text-[#667085]">
        صفحة {page} من {totalPages}
      </span>
      <button
        type="button"
        className={btn}
        disabled={page >= totalPages}
        onClick={() => onChange(page + 1)}
      >
        التالي
      </button>
    </div>
  );
}