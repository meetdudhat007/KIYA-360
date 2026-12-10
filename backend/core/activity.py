"""A record's activity -- its comments and status moves, newest last -- and
each person's bell of notifications."""

from django.apps import apps
from rest_framework import exceptions, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Comment, Notification, StatusLog


def visible_record(request, record_type, record_id):
    """The record, if this person may open it through its own API route."""
    from config.urls import router

    try:
        model = apps.get_model(record_type)
    except (LookupError, ValueError):
        raise exceptions.NotFound("No such record type.")
    for _, viewset, _ in router.registry:
        if viewset.queryset.model is model:
            view = viewset(request=request, format_kwarg=None, action="retrieve", kwargs={})
            record = view.get_queryset().filter(pk=record_id).first()
            if record is None:
                raise exceptions.NotFound("No such record, or it is not yours to see.")
            return record
    raise exceptions.NotFound("No such record type.")


class NewComment(serializers.Serializer):
    record_type = serializers.CharField()
    record_id = serializers.IntegerField()
    comment_type = serializers.ChoiceField(choices=Comment.TYPES, required=False, allow_blank=True)
    text = serializers.CharField()


def name_of(user):
    return user.full_name if user else "System"


class Activity(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        record_type, record_id = request.query_params.get("record_type"), request.query_params.get("record_id")
        visible_record(request, record_type, record_id)
        entries = [
            {"kind": "comment", "at": c.created_at, "by": name_of(c.created_by), "type": c.comment_type, "text": c.text}
            for c in Comment.objects.filter(record_type=record_type, record_id=record_id).select_related("created_by")
        ] + [
            {"kind": "status", "at": s.at, "by": name_of(s.user), "type": "", "text": f"{s.from_status} → {s.to_status}",
             "from": s.from_status, "to": s.to_status, "reason": s.reason}
            for s in StatusLog.objects.filter(record_type=record_type, record_id=record_id).select_related("user")
        ]
        return Response(sorted(entries, key=lambda entry: entry["at"]))

    def post(self, request):
        data = NewComment(data=request.data)
        data.is_valid(raise_exception=True)
        visible_record(request, data.validated_data["record_type"], data.validated_data["record_id"])
        Comment.objects.create(created_by=request.user, **data.validated_data)
        return Response(status=status.HTTP_201_CREATED)


class Bell(APIView):
    """GET: the latest notifications and how many are unread.
    POST: mark them read."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        mine = Notification.objects.filter(user=request.user)
        return Response({
            "unread": mine.filter(read=False).count(),
            "results": [
                {"id": n.id, "text": n.text, "link": n.link, "read": n.read, "at": n.created_at} for n in mine[:20]
            ],
        })

    def post(self, request):
        Notification.objects.filter(user=request.user, read=False).update(read=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class Search(APIView):
    """The search bar: documents matching every word typed (L. Search)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .search import search

        return Response({"results": search(request.query_params.get("q", ""), request)})
