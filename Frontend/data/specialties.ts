export type Specialty = {
  name: string;
  slug: string;
  image: string;
};

export const specialties: Specialty[] = [
  {
    name: "عيون",
    slug: "eyes",
    image: "/images/specialties/eyes.svg",
  },
  {
    name: "أسنان",
    slug: "dentistry",
    image: "/images/specialties/dentistry.svg",
  },
  {
    name: "جلدية",
    slug: "dermatology",
    image: "/images/specialties/dermatology.svg",
  },
  {
    name: "أطفال",
    slug: "pediatrics",
    image: "/images/specialties/pediatrics.svg",
  },
  {
    name: "باطنة",
    slug: "internal-medicine",
    image: "/images/specialties/internal-medicine.svg",
  },
  {
    name: "قلب",
    slug: "cardiology",
    image: "/images/specialties/cardiology.svg",
  },
  {
    name: "نساء وتوليد",
    slug: "gynecology",
    image: "/images/specialties/gynecology.svg",
  },
  {
    name: "عظام",
    slug: "orthopedics",
    image: "/images/specialties/orthopedics.svg",
  },
];