import random
import uuid
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from django.contrib.auth.models import BaseUserManager
from django.core.files.base import ContentFile

AVATAR_SIZE = (200, 200)
AVATAR_FONT_SIZE = 120


class UserManager(BaseUserManager):
    def create_user(self, email, name, surname, password=None, **extra_fields):
        if not email:
            raise ValueError("Email обязателен")
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, surname=surname, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, surname, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self.create_user(email, name, surname, password, **extra_fields)

    @staticmethod
    def generate_avatar(name):
        color = (
            random.randint(100, 200),
            random.randint(100, 200),
            random.randint(100, 200),
        )
        image = Image.new("RGB", AVATAR_SIZE, color)
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype("arial.ttf", AVATAR_FONT_SIZE)
        except IOError:
            font = ImageFont.load_default()
        text = name[0].upper()
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        position = (
            (AVATAR_SIZE[0] - text_width) // 2,
            (AVATAR_SIZE[1] - text_height) // 2,
        )
        draw.text(position, text, fill=(255, 255, 255), font=font)
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        filename = f"avatar_{uuid.uuid4()}.png"
        return ContentFile(buffer.getvalue(), name=filename)
