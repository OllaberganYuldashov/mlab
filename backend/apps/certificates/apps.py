from django.apps import AppConfig


class CertificatesConfig(AppConfig):
    name = "apps.certificates"
    label = "certificates"
    verbose_name = "Sertifikatlar"

    def ready(self) -> None:
        from apps.certificates import signals  # noqa: F401  # signal qabul qiluvchilarni ro'yxatga olish
