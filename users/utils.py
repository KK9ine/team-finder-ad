from django.core.exceptions import ValidationError
from django.db.models import Q

from .models import User


def validate_phone(phone, exclude_pk=None):
    """Валидация и нормализация телефонного номера."""
    if not phone:
        return phone

    if phone.startswith("8"):
        phone = "+7" + phone[1:]

    if not (phone.startswith("+7") and len(phone) == 12 and phone[1:].isdigit()):
        raise ValidationError(
            "Неверный формат номера. Используйте 8XXXXXXXXXX или +7XXXXXXXXXX"
        )

    qs = User.objects.filter(phone=phone)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise ValidationError("Пользователь с таким номером телефона уже существует")

    return phone


def validate_github_url(url):
    """Валидация ссылки на GitHub."""
    if url and "github.com" not in url:
        raise ValidationError("Ссылка должна вести на GitHub")
    return url
