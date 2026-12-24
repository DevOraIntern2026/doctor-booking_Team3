import DoctorsDirectory from "@/components/doctors/DoctorsDirectory";
import { getDoctors } from "@/lib/api";

type DoctorsPageProps = {
  searchParams: Promise<{
    q?: string;
    city?: string;
    specialty?: string;
  }>;
};

export default async function DoctorsPage({
  searchParams,
}: DoctorsPageProps) {
  const params = await searchParams;
  const doctors = await getDoctors();

  return (
    <DoctorsDirectory
      doctors={doctors}
      initialQuery={params.q ?? ""}
      initialCity={params.city ?? ""}
      initialSpecialty={params.specialty ?? ""}
    />
  );
}