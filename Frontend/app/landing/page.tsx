import DoctorsSection from "@/components/doctors/DoctorsSection";
import SpecialtiesSection from "@/components/specialties/SpecialtiesSection";
import HeroSection from "@/components/landing/HeroSection";
import HowItWorksSection from "@/components/landing/HowItWorksSection";
import AppDownloadSection from "@/components/landing/AppDownloadSection";
import ContactSection from "@/components/landing/ContactSection";
import HomeSwitch from "@/components/home/HomeSwitch";

export const dynamic = "force-dynamic";

export default function LandingPage() {
  return (
    <HomeSwitch
      specialties={<SpecialtiesSection />}
      doctors={<DoctorsSection />}
      guest={
        <main dir="rtl" className="min-h-screen bg-[#F7FAFC]">
          <HeroSection />
          <SpecialtiesSection />
          <DoctorsSection />
          <HowItWorksSection />
          <AppDownloadSection />
          <ContactSection />
        </main>
      }
    />
  );
}
