import "../models/user.js";
import "../models/speciality.js";
import "../models/doctor.js";
import User from "../models/user.js";
import Appointment from "../models/appointment.js";

const escapeRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

const paging = (query) => {
  const page = Math.max(parseInt(query.page, 10) || 1, 1);
  const limit = Math.min(Math.max(parseInt(query.limit, 10) || 20, 1), 100);
  return { page, limit };
};

// ---------------- GET /api/admin/patients?q=&page=&limit= ----------------
export const getPatients = async (req, res, next) => {
  try {
    const { page, limit } = paging(req.query);
    const search = String(req.query.q ?? "").trim();

    const filter = { role: "patient" };
    if (search) {
      const rx = new RegExp(escapeRegex(search), "i");
      filter.$or = [{ full_name: rx }, { email: rx }, { phone: rx }];
    }

    const [patients, total] = await Promise.all([
      User.find(filter)
        .select("full_name email phone gender governorate avatar created_at")
        .sort({ created_at: -1 })
        .skip((page - 1) * limit)
        .limit(limit)
        .lean(),
      User.countDocuments(filter),
    ]);

    const counts = await Appointment.aggregate([
      { $match: { patient_id: { $in: patients.map((p) => p._id) } } },
      { $group: { _id: "$patient_id", total: { $sum: 1 } } },
    ]);
    const countMap = new Map(counts.map((c) => [String(c._id), c.total]));

    res.status(200).json({
      success: true,
      data: patients.map((p) => ({
        id: p._id,
        full_name: p.full_name,
        email: p.email,
        phone: p.phone ?? null,
        gender: p.gender ?? null,
        governorate: p.governorate ?? null,
        avatar: p.avatar ?? null,
        joined_at: p.created_at,
        appointments_count: countMap.get(String(p._id)) ?? 0,
      })),
      meta: { page, limit, total, total_pages: Math.ceil(total / limit) },
    });
  } catch (err) {
    next(err);
  }
};

// ------- GET /api/admin/appointments?status=&date=YYYY-MM-DD&page=&limit= -------
export const getAdminAppointments = async (req, res, next) => {
  try {
    const { page, limit } = paging(req.query);
    const { status, date } = req.query;

    const filter = {};
    if (["upcoming", "completed", "missed", "cancelled"].includes(status)) {
      filter.status = status;
    }
    if (/^\d{4}-\d{2}-\d{2}$/.test(String(date ?? ""))) {
      const start = new Date(`${date}T00:00:00.000Z`);
      filter.appointment_date = {
        $gte: start,
        $lt: new Date(start.getTime() + 24 * 60 * 60 * 1000),
      };
    }

    const [items, total] = await Promise.all([
      Appointment.find(filter)
        .sort({ appointment_date: -1, appointment_time: -1 })
        .skip((page - 1) * limit)
        .limit(limit)
        .populate("patient_id", "full_name email phone")
        .populate({
          path: "doctor_id",
          select: "user_id speciality_id clinic_name",
          populate: [
            { path: "user_id", select: "full_name" },
            { path: "speciality_id", select: "name" },
          ],
        })
        .lean(),
      Appointment.countDocuments(filter),
    ]);

    res.status(200).json({
      success: true,
      data: items.map((a) => ({
        id: a._id,
        booking_reference: a.booking_reference,
        appointment_date: new Date(a.appointment_date).toISOString().slice(0, 10),
        appointment_time: a.appointment_time,
        status: a.status,
        notes: a.notes ?? null,
        patient: a.patient_id
          ? {
              id: a.patient_id._id,
              full_name: a.patient_id.full_name,
              email: a.patient_id.email,
              phone: a.patient_id.phone ?? null,
            }
          : null,
        doctor: a.doctor_id
          ? {
              id: a.doctor_id._id,
              full_name: a.doctor_id.user_id?.full_name ?? null,
              speciality: a.doctor_id.speciality_id?.name ?? null,
              clinic_name: a.doctor_id.clinic_name ?? null,
            }
          : null,
      })),
      meta: { page, limit, total, total_pages: Math.ceil(total / limit) },
    });
  } catch (err) {
    next(err);
  }
};
