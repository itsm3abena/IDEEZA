from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from typing import Any, Dict, List

from django.db.models import Count, F, QuerySet, Value, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from blog.models import Blog, BlogView
from .filters import ParsedFilters
from .time_utils import resolve_range, trunc_for


def blog_views_by_object_type(
    *,
    object_type: str,
    period: str,
    filters: ParsedFilters,
) -> List[Dict[str, Any]]:
    # API #1 - /analytics/blog-views/
    # object_type: 'country' | 'user'
    
    object_type = (object_type or "").lower()
    if object_type not in ("country", "user"):
        raise ValueError("object_type must be 'country' or 'user'")

    group_field = {
        "country": "blog__country__code",
        "user": "blog__author_id",
    }[object_type]

    start, end = resolve_range(period)

    qs: QuerySet[BlogView] = (
        BlogView.objects
        .select_related("blog", "blog__author", "blog__country")
        .filter(viewed_at__gte=start, viewed_at__lt=end)
    )

    if filters.q is not None:
        qs = qs.filter(filters.q)

    agg = (
        qs.values(group=F(group_field))
        .annotate(
            number_of_blogs=Count("blog", distinct=True),
            total_views=Count("id"),
        )
        .order_by("-total_views")
    )

    return [
        {
            "x": row["group"],
            "y": row["number_of_blogs"],
            "z": row["total_views"],
        }
        for row in agg
    ]


def top_entities(
    *,
    top: str,
    period: str | None,
    filters: ParsedFilters,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    # API #2 - /analytics/top/
    # top = 'user' | 'country' | 'blog'
    
    top = (top or "").lower()
    if top not in ("user", "country", "blog"):
        raise ValueError("top must be 'user', 'country' or 'blog'")

    qs: QuerySet[BlogView] = BlogView.objects.select_related(
        "blog",
        "blog__author",
        "blog__country",
    )

    if period:
        start, end = resolve_range(period)
        qs = qs.filter(viewed_at__gte=start, viewed_at__lt=end)

    if filters.q is not None:
        qs = qs.filter(filters.q)

    if top == "user":
        group_field = "blog__author_id"
        label_field = "blog__author__username"
    elif top == "country":
        group_field = "blog__country__code"
        label_field = "blog__country__name"
    else:
        group_field = "blog_id"
        label_field = "blog__title"

    agg = (
        qs.values(
            key=F(group_field),
            label=Coalesce(F(label_field), Value("")),
        )
        .annotate(total_views=Count("id"))
        .order_by("-total_views")[:limit]
    )

    return [
        {
            "x": row["key"],
            "y": row["label"],
            "z": row["total_views"],
        }
        for row in agg
    ]


def _remap_q_for_blog(q: Q) -> Q:

    def _remap(node: Q) -> Q:

        new_node = Q()
        new_node.connector = node.connector
        new_node.negated = node.negated

        new_children: list[Any] = []
        
        for child in node.children:
        
            if isinstance(child, Q):
                new_children.append(_remap(child))
        
            else:
                key, val = child
        
                if isinstance(key, str) and key.startswith("blog__"):
                    key = key[len("blog__"):]
        
                new_children.append((key, val))

        new_node.children = new_children
        return new_node

    return _remap(q)


def performance_series(
    *,
    compare: str,
    author_id: int | None,
    filters: ParsedFilters,
    start: Any | None = None,
    end: Any | None = None,
) -> List[Dict[str, Any]]:
    
    # API #3 - /analytics/performance/
    # compare = 'day' | 'week' | 'month' | 'year'
    
    if start is None or end is None:
        now = timezone.now()
        end = now
        approx_days_map = {
            "day": 30,
            "week": 7 * 12,
            "month": 30 * 12,
            "year": 365 * 5,
        }
        approx_days = approx_days_map.get(compare.lower(), 30)
        start = now - timedelta(days=approx_days)

    # views per period
    period_expr_views = trunc_for("viewed_at", compare)
    views_qs: QuerySet[BlogView] = BlogView.objects.select_related(
        "blog", "blog__author"
    )

    if author_id is not None:
        views_qs = views_qs.filter(blog__author_id=author_id)

    views_qs = views_qs.filter(viewed_at__gte=start, viewed_at__lt=end)

    if filters.q is not None:
        views_qs = views_qs.filter(filters.q)

    views_agg = (
        views_qs
        .annotate(period=period_expr_views)
        .values("period")
        .annotate(views=Count("id"))
        .order_by("period")
    )

    period_expr_blogs = trunc_for("created_at", compare)
    blogs_qs: QuerySet[Blog] = Blog.objects.select_related("author")

    if author_id is not None:
        blogs_qs = blogs_qs.filter(author_id=author_id)

    blogs_qs = blogs_qs.filter(created_at__gte=start, created_at__lt=end)

    if filters.q is not None:
        blogs_filter_q = _remap_q_for_blog(filters.q)
        blogs_qs = blogs_qs.filter(blogs_filter_q)

    blogs_agg = (
        blogs_qs
        .annotate(period=period_expr_blogs)
        .values("period")
        .annotate(number_of_blogs=Count("id"))
        .order_by("period")
    )

    data: dict[Any, Dict[str, int]] = defaultdict(
        lambda: {
            "blogs": 0, 
            "views": 0
        }
    )

    for row in blogs_agg:
        data[row["period"]]["blogs"] = row["number_of_blogs"]

    for row in views_agg:
        data[row["period"]]["views"] = row["views"]

    periods = sorted(data.keys())
    results: List[Dict[str, Any]] = []
    prev_views: int | None = None

    for period in periods:
        blogs = data[period]["blogs"]
        views = data[period]["views"]

        if prev_views is None or prev_views == 0:
            growth = 0.0 # or None : not specified on requirement 
        else:
            growth = ((views - prev_views) / prev_views) * 100.0

        results.append(
            {
                "x": {
                    "period": period.isoformat(),
                    "number_of_blogs": blogs,
                },
                "y": views,
                "z": growth,
            }
        )
        prev_views = views

    return results
