from django.urls import URLPattern, path

from apps.certificates import views

urlpatterns: list[URLPattern] = [
    path("me/certificates", views.MyCertificatesView.as_view(), name="my-certificates"),
    path(
        "certificates/verify/<str:token>",
        views.CertificateVerifyView.as_view(),
        name="certificate-verify",
    ),
    path(
        "me/certificates/<str:number>.pdf",
        views.MyCertificatePdfView.as_view(),
        name="my-certificate-pdf",
    ),
]
