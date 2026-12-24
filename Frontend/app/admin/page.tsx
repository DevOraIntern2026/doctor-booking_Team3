import Image from "next/image";
import Link from "next/link";
import { Hospital, ShieldCheck } from "lucide-react";
import { AdminShell } from "@/components/admin/AdminShell";

export default function AdminGatewayPage() {
  return (
    <AdminShell centered>
      <div className="flex w-full flex-col items-center gap-5 text-center">
        <Image src="/images/img3.png" alt="نبضة" width={200} height={66} priority className="object-contain" />
        <div>
          <h1 className="text-[28px] font-bold text-[#262626]">مرحبًا بك في إدارة نبضة</h1>
          <p className="text-[16px] font-medium text-[#667085]">
            منصة موحدة لإدارة الأطباء والمرضى والمواعيد ومتابعة عمليات المنصة.
          </p>
        </div>
        <span className="flex size-[52px] items-center justify-center rounded-[10px] bg-[#EBF9F8] text-[#2E9A93]">
          <Hospital className="size-8" />
        </span>
        <div>
          <h2 className="text-[24px] font-bold text-[#262626]">دخول المسؤولين</h2>
          <p className="text-[16px] font-medium text-[#667085]">
            إدارة خدمات المنصة ومتابعة العمليات اليومية من مكان واحد.
          </p>
        </div>
        <Link href="/admin/login"
          className="flex h-[52px] w-full items-center justify-center rounded-xl bg-[#39C0B8] text-[16px] font-medium text-[#262626]">
          دخول المسؤولين
        </Link>
        <p className="flex items-center gap-2 text-[14px] font-medium text-[#667085]">
          <ShieldCheck className="size-5" />
          حسابات المسؤولين متاحة من خلال دعوة فقط.
        </p>
      </div>
    </AdminShell>
  );
}
