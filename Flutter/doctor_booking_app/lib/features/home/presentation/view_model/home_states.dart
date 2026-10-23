class HomeStates {
  final AppTab selectedTab;
  HomeStates({this.selectedTab = AppTab.home});
  HomeStates copyWith({AppTab? selectedTab}) {
    return HomeStates(
      selectedTab: selectedTab ?? this.selectedTab,
    );
  }
}
enum AppTab{home, doctors, appointments, profile}