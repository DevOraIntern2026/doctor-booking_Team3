// ignore_for_file: unused_field

import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/core/widgets/app_search_bar.dart';
import 'package:doctor_booking_app/features/categories/presentation/widgets/categories_error_view.dart';
import 'package:doctor_booking_app/features/categories/presentation/widgets/categories_grid_view.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:doctor_booking_app/features/categories/presentation/cubit/categories_cubit.dart';
import 'package:doctor_booking_app/features/categories/presentation/cubit/categories_states.dart';

class Categories extends StatefulWidget {
  const Categories({super.key});

  @override
  State<Categories> createState() => _CategoriesState();
}

class _CategoriesState extends State<Categories> {
  @override
  void initState() {
    super.initState();
    context.read<CategoriesCubit>().getCategories();
  }
  final TextEditingController searchController = TextEditingController();
  final CategoriesCubit categoriesCubit = CategoriesCubit();
  final Color _titleColor = Color(0xFF1A4A4A);
  final Color _searchColor = Color(0xFF667085);

  @override
  void dispose() {
    searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.backgroundColor,
      appBar: AppBar(
        backgroundColor: AppColors.backgroundColor,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: Color(0xFF262626)),
          onPressed: () {
            Navigator.of(context).pop();
          },
        ),
        title: Text(
          "التخصصات الطبية",
          style: TextStyle(fontFamily: 'Cairo', fontSize: 18, color: Color(0xFF262626)),
        ),
        centerTitle: true,
      ),
      body: Padding(
        padding: EdgeInsets.all(10),
        child: Column(
          spacing: 15,
          children: [
            AppSearchBar(
              hintText: 'ابحث عن   تخصص...',
              readOnly: true,
              onTap: () => Navigator.of(context).pushNamed(AppRoutes.search),  
            ),

            Expanded(
              child: BlocBuilder<CategoriesCubit, CategoriesStates>(
                builder: (BuildContext context, state) {
                  switch(state){
                    case CategoriesLoadingState():
                      return const Center(child: CircularProgressIndicator());
                    case CategoriesSuccessState():
                      return CategoriesGridView(categories: state.categories.data,);
                    case CategoriesErrorState():
                      return CategoriesErrorView(error: state.error);
                    default:
                      return const Center(child: Text("نأسف مفيش دكاترة متاحة", style: TextStyle(fontFamily: 'Cairo', fontSize: 25, color: Colors.red),));

                  }
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}



// ignore: must_be_immutable
class SearchBar extends StatelessWidget{
  SearchBar({
    super.key,
    this.controller,
    required this.hintText,
    this.onChanged, this.onSearch
  });

  final FocusNode _focusNode = FocusNode();
  String symptoms = '';

  final TextEditingController? controller;
  final String hintText;
  final ValueChanged<String>? onChanged;
  final ValueChanged<String>? onSearch;

  void _onTypingFinished() {
    symptoms = controller!.text.trim();
    _focusNode.unfocus();
  }

  

  @override
  Widget build(BuildContext context) {
    return
    Container(
              decoration: BoxDecoration(
                border: Border.all(color: AppColors.borderColor, width: 0.1,),
                borderRadius: BorderRadius.circular(16),
                color: AppColors.whiteColor,
                boxShadow: [
                  BoxShadow(
                    color: AppColors.borderColor.withValues(alpha: 0.5),
                    spreadRadius: 2,
                    blurRadius: 7,
                    offset: const Offset(0, 3),
                  ),
                ],
              ),
              child: TextFormField(
                controller: controller,
                focusNode: _focusNode,
                textDirection: TextDirection.rtl,
                textAlign: TextAlign.right,
                keyboardType: TextInputType.multiline,
                textInputAction: TextInputAction.done,
                decoration: InputDecoration(
                  border: InputBorder.none,
                  hint: Text(
                    "",
                    style: TextStyle(
                      fontSize: 12,
                      fontFamily: 'Cairo',
                      color: AppColors.lightGreyColor,
                    ),
                    textDirection: TextDirection.rtl, 
                  ),
                  prefix: Icon(Icons.search, color: AppColors.lightGreyColor, size: 12,)
                ),
                onEditingComplete: _onTypingFinished,
                onFieldSubmitted: (_) => _onTypingFinished(),
                onTapOutside: (_) => _onTypingFinished(),
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w500,
                  color: AppColors.googleButBlackColor,
                  fontFamily: 'Cairo',
                  height: 1.5,
                ),
              ),
            );
  }
  
}
