from django.urls import path

from . import api

urlpatterns = [
    path("analytics/blog-views/", api.blog_views_endpoint),
    path("analytics/top/", api.top_endpoint),
    path("analytics/performance/", api.performance_endpoint),
]
