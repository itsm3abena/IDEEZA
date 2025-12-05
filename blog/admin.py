from django.contrib import admin
from .models import Country, Blog, BlogView


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ("code", "name")


@admin.register(Blog)
class BlogAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "country", "created_at", "is_published")
    list_filter = ("country", "is_published")
    search_fields = ("title", "author__username")


@admin.register(BlogView)
class BlogViewAdmin(admin.ModelAdmin):
    list_display = ("id", "blog", "viewer", "country", "viewed_at")
    list_filter = ("country", "viewed_at")
