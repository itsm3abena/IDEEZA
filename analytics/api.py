from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status

from .filters import parse_filters
from .services import (
    blog_views_by_object_type,
    top_entities,
    performance_series,
)


@api_view(["GET"])
def blog_views_endpoint(request):

    object_type = request.query_params.get("object_type")
    period = request.query_params.get("range", "month")
    raw_filters = request.query_params.get("filters")

    try:
        filters = parse_filters(raw_filters)
        data = blog_views_by_object_type(
            object_type=object_type,
            period=period,
            filters=filters,
        )
    except ValueError as e:
        return Response(
            {
                "detail": str(e)
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    return Response(data)


@api_view(["GET"])
def top_endpoint(request):

    top = request.query_params.get("top")
    period = request.query_params.get("range", None)
    raw_filters = request.query_params.get("filters")
    limit_raw = request.query_params.get("limit", "10")

    try:
        limit = int(limit_raw)
    except ValueError:
        limit = 10

    try:
        filters = parse_filters(raw_filters)
        data = top_entities(
            top=top,
            period=period,
            filters=filters,
            limit=limit,
        )
    except ValueError as e:
        return Response(
            {
                "detail": str(e)
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    return Response(data)


@api_view(["GET"])
def performance_endpoint(request):

    compare = request.query_params.get("compare", "month")
    author_id_raw = request.query_params.get("author_id")
    raw_filters = request.query_params.get("filters")

    try:
        author_id_int = int(author_id_raw) if author_id_raw is not None else None
    except ValueError:
        return Response(
            {
                "detail": "author_id must be an integer"
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        filters = parse_filters(raw_filters)
        data = performance_series(
            compare=compare,
            author_id=author_id_int,
            filters=filters,
        )
    except ValueError as e:
        return Response(
            {
                "detail": str(e)
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    return Response(data)
