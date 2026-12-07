from django.urls import URLPattern, path

from apps.grading import views_independent, views_instructor, views_score, views_student

urlpatterns: list[URLPattern] = [
    path(
        "labs/<str:code>/assignment",
        views_student.MyAssignmentView.as_view(),
        name="lab-assignment",
    ),
    path(
        "labs/<str:code>/submissions",
        views_student.MySubmissionsView.as_view(),
        name="lab-submissions",
    ),
    path(
        "labs/<str:code>/independent",
        views_independent.MyIndependentView.as_view(),
        name="lab-independent",
    ),
    path(
        "labs/<str:code>/independent/submissions",
        views_independent.MyIndependentSubmissionsView.as_view(),
        name="lab-independent-submissions",
    ),
    path(
        "submissions/<int:submission_id>",
        views_student.MySubmissionView.as_view(),
        name="submission",
    ),
    path(
        "submissions/<int:submission_id>/answers",
        views_student.SubmissionAnswersView.as_view(),
        name="submission-answers",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/students/<int:student_id>/submissions",
        views_instructor.StudentSubmissionsView.as_view(),
        name="section-student-submissions",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/students/<int:student_id>/independent/submissions",
        views_independent.StudentIndependentSubmissionsView.as_view(),
        name="section-student-independent-submissions",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/students/<int:student_id>/level",
        views_instructor.StudentLevelView.as_view(),
        name="section-student-level",
    ),
    path("me/score", views_score.MyScoreView.as_view(), name="my-score"),
    path(
        "sections/<int:section_id>/students/<int:student_id>/score",
        views_score.StudentScoreView.as_view(),
        name="section-student-score",
    ),
]
