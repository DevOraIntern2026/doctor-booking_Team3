import { AdminShell } from "@/components/admin/AdminShell";
import { ForgotPasswordForm } from "@/components/forgot-password-form";

export default function AdminForgotPasswordPage() {
  return (
    <AdminShell>
      <ForgotPasswordForm admin />
    </AdminShell>
  );
}
