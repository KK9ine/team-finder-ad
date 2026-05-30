from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.validators import RegexValidator, URLValidator
from django.db import models

from .managers import UserManager

MAX_LENGTH_NAME = 124
MAX_LENGTH_SURNAME = 124
MAX_LENGTH_PHONE = 12
MAX_LENGTH_ABOUT = 256
MAX_LENGTH_SKILL_NAME = 124


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=MAX_LENGTH_NAME)
    surname = models.CharField(max_length=MAX_LENGTH_SURNAME)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    phone = models.CharField(
        max_length=MAX_LENGTH_PHONE,
        unique=True,
        blank=True,
        null=True,
        validators=[
            RegexValidator(
                regex=r"^(\+7|8)\d{10}$",
                message="Номер должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX",
            )
        ],
    )
    github_url = models.URLField(blank=True, null=True, validators=[URLValidator()])
    about = models.TextField(max_length=MAX_LENGTH_ABOUT, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    groups = models.ManyToManyField(
        "auth.Group",
        related_name="custom_user_set",
        blank=True,
        verbose_name="groups",
        help_text="The groups this user belongs to.",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        related_name="custom_user_set",
        blank=True,
        verbose_name="user permissions",
        help_text="Specific permissions for this user.",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        ordering = ["email"]

    def save(self, *args, **kwargs):
        if self.phone:
            if self.phone.startswith("8"):
                self.phone = "+7" + self.phone[1:]
        if not self.avatar:
            self.avatar = UserManager.generate_avatar(self.name)
        super().save(*args, **kwargs)

    def get_full_name(self):
        return f"{self.name} {self.surname}"

    def __str__(self):
        return self.email


class Skill(models.Model):
    name = models.CharField(max_length=MAX_LENGTH_SKILL_NAME, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserSkill(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_skills")
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="skill_users"
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-added_at"]
        unique_together = ("user", "skill")

    def __str__(self):
        return f"{self.user.email} - {self.skill.name}"
