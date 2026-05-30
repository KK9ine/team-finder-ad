from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, Skill, UserSkill


class UserAdmin(BaseUserAdmin):
    # Поля, которые отображаются в списке пользователей
    list_display = ("email", "name", "surname", "is_staff", "is_active", "created_at")
    list_filter = ("is_staff", "is_active", "created_at")
    search_fields = ("email", "name", "surname")
    ordering = ("email",)

    # Поля при создании/редактировании пользователя
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (_("Personal info"), {"fields": ("name", "surname", "avatar", "about")}),
        (_("Contact info"), {"fields": ("phone", "github_url")}),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (_("Skills"), {"fields": ("skills",)}),
        (_("Important dates"), {"fields": ("last_login", "created_at")}),
    )

    # Поля при создании нового пользователя
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "name", "surname", "password1", "password2"),
            },
        ),
    )

    # Только для чтения
    readonly_fields = ("created_at",)


class SkillAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


class UserSkillAdmin(admin.ModelAdmin):
    list_display = ("user", "skill", "added_at")
    list_filter = ("added_at",)
    search_fields = ("user__email", "skill__name")
    ordering = ("-added_at",)


# Регистрируем модели
admin.site.register(User, UserAdmin)
admin.site.register(Skill, SkillAdmin)
admin.site.register(UserSkill, UserSkillAdmin)
