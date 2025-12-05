from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone


User = get_user_model()


class Country(models.Model):
    code = models.CharField(max_length=2, primary_key=True)
    name = models.CharField(max_length=64)

    def __str__(self) -> str:
        return self.code


class Blog(models.Model):
    author = models.ForeignKey(
        User,
        related_name="blogs",
        on_delete=models.CASCADE,
    )
    country = models.ForeignKey(
        Country,
        related_name="blogs",
        on_delete=models.PROTECT,
    )
    title = models.CharField(max_length=255)
    created_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.title


class BlogView(models.Model):
    blog = models.ForeignKey(
        Blog,
        related_name="views",
        on_delete=models.CASCADE,
    )
    viewer = models.ForeignKey(
        User,
        related_name="blog_views",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    country = models.ForeignKey(
        Country,
        related_name="blog_views",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    viewed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            models.Index(fields=["viewed_at"]),
            models.Index(fields=["blog"]),
            models.Index(fields=["country"]),
            models.Index(fields=["viewer"]),
        ]
