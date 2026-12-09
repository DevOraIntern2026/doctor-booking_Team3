import DoctorsSection from "@/components/doctors/DoctorsSection";
import SpecialtiesSection from "@/components/specialties/SpecialtiesSection";
import HeroSection from "@/components/landing/HeroSection";
import HowItWorksSection from "@/components/landing/HowItWorksSection";
import AppDownloadSection from "@/components/landing/AppDownloadSection";
import ContactSection from "@/components/landing/ContactSection";
export default function LandingPage() {
  return (
//     <main
//       dir="rtl"
//       className="min-h-screen bg-[#F7FAFC]"
//     >
//       {/* Hero Section */}
//       <section className="px-4 py-20">
//         <div className="mx-auto max-w-[1200px]">
//           <h1 className="font-cairo text-3xl font-bold text-[#222222]">
//             أهلاً بك في نبضة
//           </h1>

//           <p className="mt-3 font-cairo text-sm font-medium text-[#777777]">
//             نساعدك في الوصول إلى الطبيب المناسب بسهولة.
//           </p>
//         </div>
//       </section>
//    <SpecialtiesSection />
//       {/* Doctors */}
//       <DoctorsSection />
//     </main>
   <main dir="rtl" className="min-h-screen bg-[#F7FAFC]">
      <HeroSection />

      <SpecialtiesSection />

      <DoctorsSection />
      <HowItWorksSection />
      <AppDownloadSection />
      <ContactSection />
    </main>
  );
}