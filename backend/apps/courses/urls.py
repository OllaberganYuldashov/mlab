from django.urls import URLPattern, path

from apps.courses import checks_views, progress_views, quiz_preview_views, quiz_views, views

urlpatterns: list[URLPattern] = [
    path("course/topics", views.TopicListView.as_view(), name="course-topics"),
    path("course/topics/<str:code>/lecture", views.LectureView.as_view(), name="course-lecture"),
    path(
        "course/topics/<str:code>/lecture/progress",
        progress_views.LectureProgressView.as_view(),
        name="course-lecture-progress",
    ),
    path(
        "course/topics/<str:code>/lecture/checks",
        checks_views.LectureCheckView.as_view(),
        name="course-lecture-checks",
    ),
    path("course/images/<str:sha256>", views.LectureImageView.as_view(), name="course-image"),
    path("course/topics/<str:code>/quiz", quiz_views.QuizSummaryView.as_view(), name="quiz"),
    path(
        "course/topics/<str:code>/quiz/attempts",
        quiz_views.QuizStartView.as_view(),
        name="quiz-start",
    ),
    path(
        "course/quiz/attempts/<int:attempt_id>",
        quiz_views.QuizAttemptView.as_view(),
        name="quiz-attempt",
    ),
    path(
        "course/quiz/attempts/<int:attempt_id>/answers",
        quiz_views.QuizAnswersView.as_view(),
        name="quiz-answers",
    ),
    path(
        "course/quiz/attempts/<int:attempt_id>/submit",
        quiz_views.QuizSubmitView.as_view(),
        name="quiz-submit",
    ),
    # AGR-10 (#650): o'qituvchi testni talaba kabi ishlaydi (ko'rib chiqish).
    path(
        "sections/<int:section_id>/preview/topics/<str:code>/quiz",
        quiz_preview_views.PreviewQuizSummaryView.as_view(),
        name="section-preview-quiz",
    ),
    path(
        "sections/<int:section_id>/preview/topics/<str:code>/quiz/attempts",
        quiz_preview_views.PreviewQuizStartView.as_view(),
        name="section-preview-quiz-start",
    ),
    path(
        "sections/<int:section_id>/preview/quiz/attempts/<int:attempt_id>",
        quiz_preview_views.PreviewQuizAttemptView.as_view(),
        name="section-preview-quiz-attempt",
    ),
    path(
        "sections/<int:section_id>/preview/quiz/attempts/<int:attempt_id>/answers",
        quiz_preview_views.PreviewQuizAnswersView.as_view(),
        name="section-preview-quiz-answers",
    ),
    path(
        "sections/<int:section_id>/preview/quiz/attempts/<int:attempt_id>/submit",
        quiz_preview_views.PreviewQuizSubmitView.as_view(),
        name="section-preview-quiz-submit",
    ),
    path("datasets", views.DatasetListView.as_view(), name="datasets"),
    path("datasets/<slug:name>/file", views.DatasetFileView.as_view(), name="dataset-file"),
    path("course/glossary", views.GlossaryListView.as_view(), name="course-glossary"),
]
