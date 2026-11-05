import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:flutter/material.dart';

class AiScreen extends StatefulWidget {
  const AiScreen({super.key});

  @override
  State<AiScreen> createState() => _AiScreenState();
}

class _AiScreenState extends State<AiScreen> {
  static const Color _iconCircleBg = Color(0xFFFF9800);
  static const Color _inputFill = Color(0xFFFFDFB0);
  static const Color _titleColor = Color(0xFF1A4A4A);
  static const Color _subtitleColor = Color(0xFF525A6A);
  static const Color _buttonColor = Color(0xFF39C0B8);

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;

    return SafeArea(
      child: Scaffold(
        appBar: AppBar(
          backgroundColor: AppColors.whiteColor,
          leading: IconButton(
            icon: const Icon(Icons.arrow_back, color: AppColors.blackColor),
            onPressed: () {
              Navigator.of(context).pop();
            },
          ),
        ),
        body: Padding(
          padding: EdgeInsets.all(16),
          child: Column(
            spacing: 10,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Image.asset(AppAssets.messageIcon),
              Text(
                'مش عارف أنهي تخصص مناسب ليك؟',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w600,
                  color: AppColors.blackColor,
                  fontFamily: 'Cairo',
                ),
                textDirection: TextDirection.rtl,
              ),
              Text(
                'اكتب الأعراض التي تشعر بها، وسيساعدك المساعد في تحديد التخصصات المناسبة لبدء رحلة الحجز.',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: _subtitleColor,
                  fontFamily: 'Cairo',
                ),
                textDirection: TextDirection.rtl,
              ),
              Container(
                width: width,
                height: 55,
                padding: EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: _inputFill,
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Row(
                  textDirection: TextDirection.rtl,
                  crossAxisAlignment: CrossAxisAlignment.center,
                  children: [
                    Icon(Icons.error_outline, color: _iconCircleBg),
                    SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        'المساعد يقدم إرشادًا لاختيار التخصص، وليس تشخيصًا طبيًا. في حالات الطوارئ، توجه فورًا لأقرب مستشفى.',
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: _titleColor,
                          fontFamily: 'Cairo',
                        ),
                        textDirection: TextDirection.rtl,
                        overflow: TextOverflow.ellipsis,
                        maxLines: 2,
                        softWrap: true,
                      ),
                    ),
                  ],
                ),
              ),
              SizedBox(height: 150),

              TextButton(
                onPressed: () {
                  Navigator.of(context).pushNamed(AppRoutes.aiChat);
                },
                child: Container(
                  width: width,
                  height: 50,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: _buttonColor,
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Text(
                    "ابدأ الآن",
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w600,
                      color: _titleColor,
                      fontFamily: 'Cairo',
                    ),
                    textDirection: TextDirection.rtl,
                  ),
                ),
              ),

              TextButton(
                onPressed: () {
                  Navigator.of(context).pushNamed(AppRoutes.doctors);
                },
                child: Text(
                  "البحث عن طبيب مباشرةً",
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: _subtitleColor,
                    fontFamily: 'Cairo',
                  ),
                  textDirection: TextDirection.rtl,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
