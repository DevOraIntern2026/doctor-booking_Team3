"use client";

import { useCallback, useEffect, useState } from "react";
import { Plus } from "lucide-react";
import {
  type AdminSpeciality,
  createSpeciality,
  getAdminSpecialities,
  setSpecialityActive,
} from "@/lib/admin";

const field = "h-11 rounded-lg border border-[#D9E2EC] bg-white px-3";
const ERRORS_AR: Record<string, string> = {
  "Speciality already exists": "هذا التخصص موجود بالفعل",
  "Speciality name is required": "اسم التخصص مطلوب",
};

const isActive = (s: AdminSpeciality) => s.active_status !== false;

function SpecialityIcon({ icon, name }: { icon?: string | null; name: string }) {
  const box =
    "flex size-12 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-[#E1F6F4] text-[20px] font-bold text-[#2E9A93]";
  if (icon && (icon.startsWith("http") || icon.startsWith("/"))) {
    return (
      <span className={box}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={icon} alt="" className="size-8 object-contain" />
      </span>
    );
  }
  return (
    <span className={box} aria-hidden="true">
      {icon && icon.length <= 3 ? icon : name.charAt(0)}
    </span>
  );
}

function AddForm({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
  const [name, setName] = useState("");
  const [icon, setIcon] = useState("");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!name.trim()) {
      setError(ERRORS_AR["Speciality name is required"]);
      return;
    }
    setLoading(true);
    try {
      await createSpeciality({
        name: name.trim(),
        icon: icon.trim(),
        description: description.trim(),
      });
      onDone();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      setError(ERRORS_AR[msg] ?? (msg || "تعذر إضافة التخصص، حاول مرة أخرى"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form
      onSubmit={submit}
      className="flex flex-col gap-4 rounded-2xl border border-[#D9E2EC] bg-white p-5"
    >
      <h2 className="text-[20px] font-bold text-[#262626]">إضافة تخصص</h2>

      <label className="flex flex-col gap-2 text-[16px] font-medium text-[#262626]">
        اسم التخصص
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="مثال: طب الأطفال"
          className={field}
        />
      </label>

      <label className="flex flex-col gap-2 text-[16px] font-medium text-[#262626]">
        <span>
          الأيقونة <span className="text-[13px] font-normal text-[#667085]">(اختياري)</span>
        </span>
        <input
          value={icon}
          onChange={(e) => setIcon(e.target.value)}
          placeholder="رابط الصورة أو رمز تعبيري"
          dir="ltr"
          className={field}
        />
      </label>

      <label className="flex flex-col gap-2 text-[16px] font-medium text-[#262626]">
        <span>
          الوصف <span className="text-[13px] font-normal text-[#667085]">(اختياري)</span>
        </span>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={3}
          className="resize-none rounded-lg border border-[#D9E2EC] bg-white p-3"
        />
      </label>

      {error && (
        <p role="alert" className="text-[14px] font-medium text-red-600">
          {error}
        </p>
      )}

      <div className="flex gap-3">
        <button
          type="submit"
          disabled={loading}
          className="h-11 rounded-lg bg-[#2E9A93] px-6 text-[16px] font-medium text-white hover:bg-[#278780] disabled:opacity-60"
        >
          {loading ? "جارٍ الحفظ..." : "حفظ التخصص"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="h-11 rounded-lg border border-[#D9E2EC] bg-white px-6 text-[16px] text-[#667085] hover:bg-[#F7FAFC]"
        >
          إلغاء
        </button>
      </div>
    </form>
  );
}

export default function AdminSpecialitiesPage() {
  const [items, setItems] = useState<AdminSpeciality[] | null>(null);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const [adding, setAdding] = useState(false);
  const [busyId, setBusyId] = useState("");

  const load = useCallback(() => {
    getAdminSpecialities()
      .then(setItems)
      .catch(() => setError("تعذر تحميل التخصصات"));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const toggle = async (s: AdminSpeciality) => {
    const next = !isActive(s);
    if (!next && !window.confirm(`إيقاف تخصص "${s.name}"؟ لن يظهر للمرضى.`)) return;
    setBusyId(s._id);
    setError("");
    try {
      await setSpecialityActive(s._id, next);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "حدث خطأ، حاول مرة أخرى");
    } finally {
      setBusyId("");
    }
  };

  const q = query.trim().toLowerCase();
  const list = (items ?? []).filter(
    (s) =>
      (!status || (status === "active") === isActive(s)) &&
      `${s.name} ${s.description ?? ""}`.toLowerCase().includes(q)
  );

  return (
    <div className="mx-auto flex max-w-[1020px] flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[24px] font-bold text-[#262626]">التخصصات الطبية</h1>
          {items && <p className="text-[14px] text-[#667085]">{items.length} تخصص</p>}
        </div>
        {!adding && (
          <button
            type="button"
            onClick={() => setAdding(true)}
            className="flex h-11 items-center gap-2 rounded-lg bg-[#2E9A93] px-5 text-[16px] font-medium text-white hover:bg-[#278780]"
          >
            <Plus className="size-5" />
            إضافة تخصص
          </button>
        )}
      </div>

      {adding && (
        <AddForm
          onCancel={() => setAdding(false)}
          onDone={() => {
            setAdding(false);
            load();
          }}
        />
      )}

      <div className="flex flex-wrap gap-3">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="ابحث عن تخصص"
          aria-label="البحث عن تخصص"
          className={`${field} min-w-[220px] flex-1`}
        />
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          aria-label="الحالة"
          className={field}
        >
          <option value="">كل الحالات</option>
          <option value="active">مفعّل</option>
          <option value="inactive">موقوف</option>
        </select>
      </div>

      {error && (
        <p role="alert" className="text-red-600">
          {error}
        </p>
      )}
      {!items && !error && <p className="text-[#667085]">جارٍ التحميل...</p>}
      {items && list.length === 0 && <p className="text-[#667085]">لا توجد تخصصات مطابقة</p>}

      <ul className="flex flex-col gap-3">
        {list.map((s) => {
          const active = isActive(s);
          return (
            <li
              key={s._id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D9E2EC] bg-white p-4"
            >
              <div className="flex min-w-0 items-center gap-3">
                <SpecialityIcon icon={s.icon} name={s.name} />
                <div className="min-w-0">
                  <p className="font-bold text-[#262626]">{s.name}</p>
                  <p className="line-clamp-1 text-[13px] text-[#667085]">
                    {s.description || "بدون وصف"} · {s.doctors_count} طبيب
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3">
                <span
                  className={`rounded-lg px-3 py-1 text-[13px] ${
                    active ? "bg-[#E1F6F4] text-[#2E9A93]" : "bg-[#F2F4F7] text-[#667085]"
                  }`}
                >
                  {active ? "مفعّل" : "موقوف"}
                </span>
                <button
                  type="button"
                  disabled={busyId === s._id}
                  onClick={() => toggle(s)}
                  className={`h-9 rounded-lg border px-4 text-[14px] disabled:opacity-60 ${
                    active
                      ? "border-[#D9E2EC] text-[#667085] hover:bg-[#F7FAFC]"
                      : "border-[#2E9A93] text-[#2E9A93] hover:bg-[#E1F6F4]"
                  }`}
                >
                  {active ? "إيقاف" : "تفعيل"}
                </button>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
