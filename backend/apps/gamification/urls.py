from django.urls import URLPattern, path

from apps.gamification import views

urlpatterns: list[URLPattern] = [
    path("me/xp", views.MyXpView.as_view(), name="my-xp"),
]
