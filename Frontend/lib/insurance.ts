import { getToken } from "@/lib/api";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  "https://vercel-hospital-management-system.vercel.app/api";

export type Insurance = {
  insurance_company: string;
  card_last4: string;
  expiry_date: string;
  birth_date: string | null;
  coverage_percentage: number | null;
  status: "active" | "inactive";
};

export async function insuranceRequest(method = "GET", body?: object): Promise<Insurance | null> {
  const res = await fetch(`${BASE_URL}/insurance`, {
    method,
    cache: "no-store",
    headers: {
      Authorization: `Bearer ${getToken()}`,
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (method === "GET" && res.status === 404) return null; // مفيش تأمين متسجل
  if (!res.ok) throw new Error(data?.message ?? `Request failed (${res.status})`);
  return data.data ?? null;
}

// الـ Backend بيخزن أول يوم في الشهر، والكارت صالح لآخر الشهر
export function expiryParts(date: string) {
  const d = new Date(new Date(date).getTime() + 12 * 60 * 60 * 1000);
  return { month: d.getUTCMonth() + 1, year: d.getUTCFullYear() };
}

export function isUsable(i: Insurance) {
  const { month, year } = expiryParts(i.expiry_date);
  const now = new Date();
  return i.status === "active" && year * 12 + month >= now.getFullYear() * 12 + now.getMonth() + 1;
}
