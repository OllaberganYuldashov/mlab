from django.urls import URLPattern, path

from apps.gamification import views

urlpatterns: list[URLPattern] = [
    path("me/xp", views.MyXpView.as_view(), name="my-xp"),
    path("me/gamification", views.MyGamificationView.as_view(), name="my-gamification"),
    path(
        "sections/<int:section_id>/leaderboard",
        views.LeaderboardView.as_view(),
        name="section-leaderboard",
    ),
]
