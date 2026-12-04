from django.urls import path

from apps.tutor import views

urlpatterns = [
    path("labs/<str:code>/tutor", views.TutorAskView.as_view(), name="tutor-ask"),
]
