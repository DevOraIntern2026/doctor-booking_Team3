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

export type ApiReview = {
  _id?: string;
  rating: number;
  comment: string;
  name?: string;
  createdAt?: string;
};

export type ReviewsResult = {
  reviews: ApiReview[];
  average: number;
  count: number;
};

export async function getReviews(id: string): Promise<ReviewsResult> {
  try {
    const res = await apiGet<{
      data: ApiReview[];
      meta: { rating_average: number; rating_count: number };
    }>(`/doctors/${id}/reviews`);
    return {
      reviews: res.data,
      average: res.meta.rating_average,
      count: res.meta.rating_count,
    };
  } catch {
    return { reviews: [], average: 0, count: 0 };
  }
}

export type ScheduleDay = {
  date: string;
  display_date: string;
  slots: string[];
};

export async function getSchedule(id: string): Promise<ScheduleDay[]> {
  try {
    const res = await apiGet<{ data: { days: ScheduleDay[] } }>(
      `/doctors/${id}/schedule`
    );
    return res.data.days;
  } catch {
    return [];
  }
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const token = getToken();
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.message ?? `Request failed (${res.status})`);
  }
  return data as T;
}

export function saveToken(token: string) {
  try {
    localStorage.setItem("token", token);
  } catch {}
}

export function getToken(): string | null {
  try {
    return localStorage.getItem("token");
  } catch {
    return null;
  }
}
