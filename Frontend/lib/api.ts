const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  "https://vercel-hospital-management-system.vercel.app/api";

export async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`API error ${res.status} on ${path}`);
  }
  return res.json();
}

type ApiDoctor = {
  doctor_id: string;
  name: string;
  speciality: string;
  image: string;
  rating: number;
  consultation_fee: number;
  works_today: boolean;
  governorate: string;
};

export type Doctor = {
  id: string;
  name: string;
  specialty: string;
  rating: number;
  price: number;
  available: boolean;
  city: string;
  image: string;
};

export async function getDoctors(): Promise<Doctor[]> {
  try {
    const res = await apiGet<{ data: ApiDoctor[] }>("/doctors");
    return res.data.map((d) => ({
      id: d.doctor_id,
      name: d.name,
      specialty: d.speciality,
      rating: d.rating,
      price: d.consultation_fee,
      available: d.works_today,
      city: d.governorate,
      image: d.image,
    }));
  } catch {
    return [];
  }
}