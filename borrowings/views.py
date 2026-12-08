import html

from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import mixins, viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from borrowings.models import Borrowing
from borrowings.serializers import (
    BorrowingListSerializer,
    BorrowingDetailSerializer,
    BorrowingCreateSerializer,
    BorrowingReturnSerializer,
)
from borrowings.telegram_helper import send_telegram_message


class BorrowingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Borrowing.objects.select_related("book", "user")
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        queryset = super().get_queryset()

        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)
        else:
            user_id = self.request.query_params.get("user_id")
            if user_id:
                if not user_id.isdigit():
                    raise ValidationError(
                        {"user_id": "user_id must be a positive integer."}
                    )
                queryset = queryset.filter(user_id=int(user_id))

        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            is_active_bool = is_active.lower() == "true"
            queryset = queryset.filter(
                actual_return_date__isnull=is_active_bool
            )

        return queryset

    def get_serializer_class(self):
        if self.action == "list":
            return BorrowingListSerializer
        if self.action == "retrieve":
            return BorrowingDetailSerializer
        if self.action == "create":
            return BorrowingCreateSerializer
        if self.action == "return_borrowing":
            return BorrowingReturnSerializer
        return BorrowingListSerializer

    def perform_create(self, serializer):
        borrowing = serializer.save(user=self.request.user)
        title = html.escape(borrowing.book.title)
        author = html.escape(borrowing.book.author)
        email = html.escape(borrowing.user.email)

        message = (
            f"📚 <b>New Borrowing Created!</b>\n"
            f"<b>Book:</b> {title} ({author})\n"
            f"<b>User:</b> {email}\n"
            f"<b>Borrow date:</b> {borrowing.borrow_date}\n"
            f"<b>Expected return:</b> {borrowing.expected_return_date}"
        )
        transaction.on_commit(lambda: send_telegram_message(message))

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="is_active",
                type=OpenApiTypes.BOOL,
                description="Filter by active status "
                            "(true = not returned yet, "
                            "false = already returned). "
                            "Example: ?is_active=true",
                required=False,
            ),
            OpenApiParameter(
                name="user_id",
                type=OpenApiTypes.INT,
                description="Filter borrowings by specific user ID "
                            "(available for admin users only). "
                            "Example: ?user_id=1",
                required=False,
            ),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Return a borrowed book",
        description=(
            "Marks the borrowing as returned "
            "by setting actual_return_date to today's date "
            "and increases the corresponding book's inventory by 1. "
            "Cannot be called twice for the same borrowing."
        ),
        request=None,
        responses={200: BorrowingReturnSerializer},
    )
    @action(
        methods=["POST"],
        detail=True,
        url_path="return",
        permission_classes=[IsAuthenticated],
    )
    def return_borrowing(self, request, pk=None):
        borrowing = self.get_object()
        serializer = self.get_serializer(borrowing, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
