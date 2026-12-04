from django.urls import path

from apps.tutor import views

urlpatterns = [
    path("labs/<str:code>/tutor", views.TutorAskView.as_view(), name="tutor-ask"),
    path(
        "sections/<int:section_id>/students/<int:student_id>/tutor-log",
        views.TutorLogView.as_view(),
        name="tutor-log",
    ),
]
