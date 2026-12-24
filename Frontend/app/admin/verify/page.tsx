import { AdminShell } from "@/components/admin/AdminShell";
import { VerifyCodeForm } from "@/components/varifyform";

export default function AdminVerifyPage() {
  return (
    <AdminShell>
      <VerifyCodeForm admin />
    </AdminShell>
  );
}
