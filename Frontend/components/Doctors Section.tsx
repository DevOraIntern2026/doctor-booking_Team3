import React from "react";
import { ArrowLeft, MapPin, Clock, Star } from "lucide-react";

export default function DoctorsSection() {
    const doctors = [
        {
            id: 1,
            name: "د. سارة إبراهيم رضا",
            specialty: "أخصائية طب الأطفال",
            location: "المعادي · القاهرة",
            nextAvailable: "5:30 م",
            price: "يبدأ من 350 جنيه",
            rating: "4.9",
            isAvailableToday: true,
            image: "/images/Drsara.jpg",
        },
        {
            id: 1,
            name: "د. سارة إبراهيم رضا",
            specialty: "أخصائية طب الأطفال",
            location: "المعادي · القاهرة",
            nextAvailable: "5:30 م",
            price: "يبدأ من 350 جنيه",
            rating: "4.9",
            isAvailableToday: true,
            image: "/images/Drsara.jpg",
        },
        {
            id: 1,
            name: "د. سارة إبراهيم رضا",
            specialty: "أخصائية طب الأطفال",
            location: "المعادي · القاهرة",
            nextAvailable: "5:30 م",
            price: "يبدأ من 350 جنيه",
            rating: "4.9",
            isAvailableToday: true,
            image: "/images/Drsara.jpg",
        },
    ]

    return (
        <section className="relative w-full bg-[#F7FAFC] py-[54px] overflow-hidden flex justify-center">

            {/* Main Container */}
            <div className="w-full max-w-[1248px] px-4 flex flex-col items-start gap-[26px]">

                <div className="w-full flex flex-row justify-between items-center">

                    <div className="flex items-center gap-2 cursor-pointer group">
                        <ArrowLeft className="w-[24.75px] h-[24.75px] text-[#0151C4] group-hover:-translate-x-1 transition-transform" />
                        <span className="font-['Cairo'] font-medium text-[16px] leading-[150%] text-[#0151C4]">
                            عرض كل الأطباء
                        </span>
                    </div>
                    <div className="flex flex-col items-end gap-2 text-right">
                        <h3 className="font-['Cairo'] font-bold text-[26px] leading-[131%] text-[#262626]">
                            أطباء مميزون
                        </h3>
                        <span className="font-['Cairo'] font-normal text-[16px] leading-[150%] text-[#667085]">
                            احجز موعد مع أفضل الأطباء
                        </span>
                    </div>

                </div>

                <div className="w-full grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {doctors.map((doctor) => (
                        <div
                            key={doctor.id}
                            className="box-border flex flex-col justify-between w-full max-w-[405px] h-[413px] bg-white border border-[#D9E2EC] rounded-[16px] relative overflow-hidden shadow-sm hover:shadow-md transition-shadow"
                        >
                            <div className="absolute top-0 inset-x-0 p-5 flex justify-between items-center z-10">

                                {doctor.isAvailableToday && (
                                    <div className="flex items-center gap-1 bg-[#EDFAED] px-2 py-1 rounded-[8px]">
                                        <span className="font-['Cairo'] font-medium text-[12px] text-[#47CA4C]">
                                            متاح اليوم
                                        </span>
                                        <span className="w-[6px] h-[6px] bg-[#47CA4C] rounded-full"></span>
                                    </div>
                                )}
                                <div className="flex items-center gap-1 bg-[#E6EEF9] px-2 py-1 rounded-[8px]">
                                    <span className="font-['Cairo'] font-medium text-[14px] text-[#262626]">
                                        {doctor.rating}
                                    </span>
                                    <Star className="w-[18px] h-[18px] text-[#FF9800] fill-[#FF9800]" />
                                </div>
                            </div>

                            <div className="absolute top-0 inset-x-0 h-[210px] overflow-hidden rounded-t-[16px]">
                                <img
                                    src={doctor.image}
                                    alt={doctor.name}
                                    className="w-full h-full object-cover object-top"
                                />
                                <div className="absolute inset-0 bg-gradient-to-b from-[rgba(255,255,255,0.05)] via-[rgba(255,255,255,0.5)] to-white"></div>
                            </div>

                            <div className="absolute bottom-0 inset-x-0 p-5 flex flex-col items-center gap-4 bg-white/80 backdrop-blur-[2px]">

                                <div className="flex flex-col items-center gap-2 w-full">

                                    <div className="flex flex-col items-center gap-2">
                                        <h4 className="font-['Cairo'] font-bold text-[18px] text-[#262626] text-center">
                                            {doctor.name}
                                        </h4>
                                        <span className="bg-[#D9E5F6] px-3 py-1 rounded-[16px] font-['Cairo'] font-normal text-[14px] text-[#262626] text-center">
                                            {doctor.specialty}
                                        </span>
                                    </div>

                                    <div className="flex flex-col items-center gap-2 w-full pt-2 border-t border-[#F0F4F8]">
                                        <div className="w-full flex justify-between items-center text-[14px] text-[#667085]">

                                            <div className="flex items-center gap-1">
                                                <span>{doctor.location}</span>
                                                <MapPin className="w-[18px] h-[18px] text-[#667085]" />
                                            </div>

                                            {/* Next Available Time */}
                                            <div className="flex items-center gap-1">
                                                <span>أقرب موعد: {doctor.nextAvailable}</span>
                                                <Clock className="w-[18px] h-[18px] text-[#667085]" />
                                            </div>

                                        </div>

                                        <div className="w-full flex justify-center">
                                            <span className="font-['Cairo'] font-medium text-[16px] text-[#262626] text-center">
                                                {doctor.price}
                                            </span>
                                        </div>
                                    </div>

                                </div>

                                <div className="flex flex-row justify-center items-center gap-3 w-full">
                                    <button className="flex-1 bg-[#0151C4] text-white py-2.5 rounded-[12px] font-['Cairo'] font-medium text-[16px] hover:bg-[#0141a0] transition-colors">
                                        حجز سريع                                    </button>
                                    <button className="border border-[#0151C4] text-[#0151C4] px-4 py-2.5 rounded-[12px] font-['Cairo'] font-medium text-[16px] hover:bg-[#E6EEF9] transition-colors">
                                        عرض الملف
                                    </button>
                                </div>

                            </div>

                        </div>
                    ))}
                </div>

            </div>
        </section>
    );
}