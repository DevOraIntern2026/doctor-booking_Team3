import DoctorsDirectory from "@/components/doctors/DoctorsDirectory";

type DoctorsPageProps = {
  searchParams: Promise<{
    q?: string;
    city?: string;
  }>;
};

export default async function DoctorsPage({
  searchParams,
}: DoctorsPageProps) {
  const params = await searchParams;

  return (
    <DoctorsDirectory
      initialQuery={params.q ?? ""}
      initialCity={params.city ?? ""}
    />
  );
}