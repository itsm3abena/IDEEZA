from datetime import timedelta
from typing import Tuple

from django.utils import timezone
from django.db.models import DateTimeField, Func
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth, TruncYear


def resolve_range(period: str) -> Tuple:
    # period: 'week' | 'month' | 'year'
    now = timezone.now()
    period = (period or "").lower()

    if period == "week":
        delta = timedelta(days=7)
    elif period == "month":
        delta = timedelta(days=30)
    elif period == "year":
        delta = timedelta(days=365)
    else:
        delta = timedelta(days=30)

    start = now - delta
    return start, now


TRUNC_MAP: dict[str, type[Func]] = {
    "day": TruncDay,
    "week": TruncWeek,
    "month": TruncMonth,
    "year": TruncYear,
}


def trunc_for(field_name: str, compare: str) -> Func:
    # compare: 'day' | 'week' | 'month' | 'year'
    compare = (compare or "").lower()
    func_cls = TRUNC_MAP.get(compare, TruncDay)
    return func_cls(field_name, output_field=DateTimeField())
