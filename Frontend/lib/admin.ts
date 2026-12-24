const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  "https://vercel-hospital-management-system.vercel.app/api";

export type AdminDoctor = {
  doctor_id: string;
  name?: string;
  email?: string;
  speciality?: string;
  image: string | null;
  rating: number;
  is_active: boolean;
  approval_status: "pending" | "accepted" | "cancelled";
};

async function adminGet<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}/admin${path}`, {
    cache: "no-store",
    headers: { Authorization: `Bearer ${localStorage.getItem("adminToken")}` },
  });
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

export const getAdminDoctors = () =>
  adminGet<{ data: AdminDoctor[] }>("/adminviewdr").then((r) => r.data);

export const getSpecialitiesCount = () =>
  adminGet<{ count: number }>("/admingetallspec").then((r) => r.count);
