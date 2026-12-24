// Frontend/lib/appointments.ts
import { getToken } from "@/lib/api";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  "https://vercel-hospital-management-system.vercel.app/api";

export type Appointment = {
  id: string;
  booking_reference: string;
  appointment_date: string; // YYYY-MM-DD
  appointment_time: string; // HH:mm
  status: "upcoming" | "completed" | "missed" | "cancelled";
  notes: string | null;
  doctor: {
    id: string;
    full_name: string | null;
    title: string | null;
    speciality: string | null;
    image: string | null;
    clinic_name: string | null;
    clinic_address: string | null;
    area: string | null;
    governorate: string | null;
    consultation_fee: number | null;
  } | null;
};

export class AuthError extends Error {}

async function authRequest<T>(path: string, method = "GET"): Promise<T> {
  const token = getToken();
  if (!token) throw new AuthError("سجّل الدخول لعرض مواعيدك");

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    cache: "no-store",
    headers: { Authorization: `Bearer ${token}` },
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) throw new AuthError("انتهت الجلسة، سجّل الدخول مرة أخرى");
  if (!res.ok) throw new Error(data?.message ?? `Request failed (${res.status})`);
  return data as T;
}

export function getMyAppointments(tab: "upcoming" | "past", page = 1) {
  return authRequest<{ data: Appointment[]; meta: { total_pages: number } }>(
    `/user/appointments?tab=${tab}&page=${page}&limit=10`
  );
}

export function cancelAppointment(id: string) {
  return authRequest(`/appointments/${id}/cancel`, "PATCH");
}

/** "7:30 PM" أو "7:30 م" أو "19:30" ← "19:30" */
export function to24h(time: string): string {
  const match = time.trim().match(/^(\d{1,2}):(\d{2})\s*(AM|PM|ص|م)?$/i);
  if (!match) return time;
  const [, h, min, period] = match;
  let hour = Number(h);
  if (period) {
    const pm = period.toUpperCase() === "PM" || period === "م";
    hour = (hour % 12) + (pm ? 12 : 0);
  }
  return `${String(hour).padStart(2, "0")}:${min}`;
}

export function getAppointment(id: string) {
  return authRequest<{ data: Appointment }>(`/appointments/${id}`);
}

export function formatDate(date: string) {
  return new Intl.DateTimeFormat("ar-EG-u-nu-latn", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${date}T00:00:00Z`));
}

export function formatTime(time: string) {
  const [h, m] = time.split(":").map(Number);
  return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "ص" : "م"}`;
}
