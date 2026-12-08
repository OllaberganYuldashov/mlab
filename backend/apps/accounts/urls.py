from django.urls import URLPattern, path

from apps.accounts import profile_views, views

urlpatterns: list[URLPattern] = [
    path("auth/register", views.RegisterView.as_view(), name="auth-register"),
    path("auth/csrf", views.CsrfView.as_view(), name="auth-csrf"),
    path("auth/login", views.LoginView.as_view(), name="auth-login"),
    path("auth/logout", views.LogoutView.as_view(), name="auth-logout"),
    path("auth/me", views.MeView.as_view(), name="auth-me"),
    path("auth/change-password", views.ChangePasswordView.as_view(), name="auth-change-password"),
    path(
        "users/<int:user_id>/reset-password",
        views.ResetPasswordView.as_view(),
        name="user-reset-password",
    ),
    path("instructors", views.InstructorCreateView.as_view(), name="instructor-create"),
    path("instructors/<int:user_id>", views.InstructorLimitView.as_view(), name="instructor-limit"),
    path("policy", views.PolicyVersionView.as_view(), name="policy-version"),
    path("directions", views.DirectionListView.as_view(), name="directions"),
    # AUTH-09 (#365): profil
    path("me/profile", profile_views.MyProfileView.as_view(), name="my-profile"),
    path("me/profile/photo", profile_views.MyProfilePhotoView.as_view(), name="my-profile-photo"),
    path(
        "users/<int:user_id>/profile", profile_views.UserProfileView.as_view(), name="user-profile"
    ),
    path(
        "profile-photos/<str:token>",
        profile_views.ProfilePhotoView.as_view(),
        name="profile-photo",
    ),
]
