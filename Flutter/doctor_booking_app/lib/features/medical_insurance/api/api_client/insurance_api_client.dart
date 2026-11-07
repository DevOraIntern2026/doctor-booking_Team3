import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';

import '../../data/models/add_insurance_request_dto.dart';
import '../../data/models/insurance_response.dart';

part 'insurance_api_client.g.dart';

/// كل الـ requests على نفس الـ endpoint (`insurance`).
/// الـ Bearer token بيتحط لوحده من `AuthInterceptor`.
@singleton
@RestApi()
abstract class InsuranceApiClient {
  @factoryMethod
  factory InsuranceApiClient(Dio dio) = _InsuranceApiClient;

  @GET(ApiEndPoints.insurance)
  Future<InsuranceResponse> getInsurance();

  @POST(ApiEndPoints.insurance)
  Future<InsuranceResponse> addInsurance(
    @Body() AddInsuranceRequestDto request,
  );

  /// نفس الـ body بتاع الـ POST.
  @PUT(ApiEndPoints.insurance)
  Future<InsuranceResponse> updateInsurance(
    @Body() AddInsuranceRequestDto request,
  );

  /// من غير body. بنرجّع الرد زي ما هو (dynamic) عشان شكل رد الحذف
  /// ممكن يختلف (رسالة بس، أو فاضي).
  @DELETE(ApiEndPoints.insurance)
  Future<dynamic> deleteInsurance();
}
