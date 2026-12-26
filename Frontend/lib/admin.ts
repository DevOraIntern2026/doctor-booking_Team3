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

export type AdminSpeciality = {
  _id: string;
  name: string;
  icon?: string | null;
  description?: string | null;
  active_status?: boolean; // ممكن تكون undefined في التخصصات القديمة، وده معناه مفعّل
  doctors_count: number;
};

async function adminGet<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}/admin${path}`, {
    cache: "no-store",
    headers: { Authorization: `Bearer ${localStorage.getItem("adminToken")}` },
  });
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

async function adminSend<T>(
  method: "POST" | "PATCH",
  path: string,
  body?: unknown
): Promise<T> {
  const res = await fetch(`${BASE_URL}/admin${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${localStorage.getItem("adminToken")}`,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data?.message ?? `Request failed (${res.status})`);
  return data as T;
}

export const getAdminDoctors = () =>
  adminGet<{ data: AdminDoctor[] }>("/adminviewdr").then((r) => r.data);

export const getSpecialitiesCount = () =>
  adminGet<{ count: number }>("/admingetallspec").then((r) => r.count);

export const getAdminSpecialities = () =>
  adminGet<{ data: AdminSpeciality[] }>("/admingetallspec").then((r) => r.data);

export const createSpeciality = (input: {
  name: string;
  icon?: string;
  description?: string;
}) =>
  adminSend<{ data: AdminSpeciality }>("POST", "/addspec", {
    name: input.name,
    icon: input.icon || undefined,
    description: input.description || undefined,
  });

export const setSpecialityActive = (id: string, active: boolean) =>
  adminSend("PATCH", `/${active ? "activatespec" : "deactivatespec"}/${id}`);

export const setDoctorStatus = (
  id: string,
  action: "accept" | "cancel" | "activate" | "deactivate"
) => {
  const path = {
    accept: "adminacceptdr",
    cancel: "admincancelldr",
    activate: "adminactivatedr",
    deactivate: "admindeactivatedr",
  }[action];
  return adminSend("PATCH", `/${path}/${id}`);
};

export type NewDoctorInput = {
  full_name: string;
  email: string;
  password: string;
  speciality_id: string;
  consultation_fee: number;
  phone?: string;
  title?: string;
  bio?: string;
  education_and_qualifications?: string;
  years_of_experience?: number;
  clinic_name?: string;
  clinic_phone?: string;
  clinic_address?: string;
  governorate?: string;
  area?: string;
  languages?: string[];
  license_number?: string;
  slot_duration_minutes?: number;
  schedule?: {
    working_days: number[]; // 0 = الأحد ... 6 = السبت
    start_time: string; // "HH:mm"
    end_time: string;
    break_start?: string;
    break_end?: string;
  };
};

export const createDoctor = (input: NewDoctorInput) =>
  adminSend<{ data: { doctor_id: string } }>("POST", "/adddoctor", input);

export type Paged<T> = {
  data: T[];
  meta: { page: number; limit: number; total: number; total_pages: number };
};

export type AdminPatient = {
  id: string;
  full_name: string;
  email: string;
  phone: string | null;
  gender: "male" | "female" | null;
  governorate: string | null;
  avatar: string | null;
  joined_at: string;
  appointments_count: number;
};

export type AppointmentStatus = "upcoming" | "completed" | "missed" | "cancelled";

export type AdminAppointment = {
  id: string;
  booking_reference: string;
  appointment_date: string; // YYYY-MM-DD
  appointment_time: string; // HH:mm
  status: AppointmentStatus;
  notes: string | null;
  patient: { id: string; full_name: string; email: string; phone: string | null } | null;
  doctor: {
    id: string;
    full_name: string | null;
    speciality: string | null;
    clinic_name: string | null;
  } | null;
};

const qs = (params: Record<string, string | number | undefined>) => {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== "") sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
};

export const getAdminPatients = (p: { q?: string; page?: number }) =>
  adminGet<Paged<AdminPatient>>(`/patients${qs(p)}`);

export const getAdminAppointments = (p: { status?: string; date?: string; page?: number }) =>
  adminGet<Paged<AdminAppointment>>(`/appointments${qs(p)}`);
