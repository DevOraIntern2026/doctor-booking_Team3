import { BookingFlow } from "@/components/booking/BookingFlow";

export const metadata = { title: "حجز موعد | نبضة" };

export default function BookingPage() {
  return (
    <main dir="rtl" className="min-h-screen bg-[#F7FAFC] font-cairo">
      <BookingFlow />
    </main>
  );
}
