from django.db import models
from django.conf import settings
from django.utils.text import slugify


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)   # görünen ad (TR)
    slug = models.SlugField(max_length=50, unique=True)   # sabit anahtar (EN)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class UserRole(models.Model):
    # Tek hesap = tek rol
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="role_link"
    )
    role = models.ForeignKey(
        Role, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="user_links"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} -> {self.role}"

