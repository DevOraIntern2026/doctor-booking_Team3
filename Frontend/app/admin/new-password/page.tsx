import { AdminShell } from "@/components/admin/AdminShell";
import { NewPasswordForm } from "@/components/new-password";

export default function AdminNewPasswordPage() {
  return (
    <AdminShell>
      <NewPasswordForm admin />
    </AdminShell>
  );
}
