from datetime import date
from django.db import transaction
from django.db.models import F
from rest_framework import serializers

from books.models import Book
from books.serializers import BookSerializer
from borrowings.models import Borrowing


class BorrowingListSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
            "book_title",
            "user_email",
        )


class BorrowingDetailSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)

    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
            "book",
            "user",
        )


class BorrowingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Borrowing
        fields = ("id", "borrow_date", "expected_return_date", "book")

    def validate_book(self, book):
        if book.inventory == 0:
            raise serializers.ValidationError(
                "This book is currently out of stock."
            )
        return book

    def validate_expected_return_date(self, expected_return_date):
        if expected_return_date < date.today():
            raise serializers.ValidationError(
                "Expected return date cannot be in the past."
            )
        return expected_return_date

    def create(self, validated_data):
        with transaction.atomic():
            book = (
                Book.objects.select_for_update().get(
                    pk=validated_data["book"].pk)
            )
            if book.inventory == 0:
                raise serializers.ValidationError(
                    "This book is currently out of stock."
                )
            book.inventory = F("inventory") - 1
            book.save(update_fields=["inventory"])
            book.refresh_from_db(fields=["inventory"])
            validated_data["book"] = book
            return Borrowing.objects.create(**validated_data)


class BorrowingReturnSerializer(serializers.ModelSerializer):
    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date"
        )
        read_only_fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date"
        )

    def validate(self, attrs):
        if self.instance.actual_return_date is not None:
            raise serializers.ValidationError(
                "This borrowing has already been returned."
            )
        return attrs

    def update(self, instance, validated_data):
        with transaction.atomic():
            borrowing = (
                Borrowing.objects.select_for_update().get(pk=instance.pk)
            )
            if borrowing.actual_return_date is not None:
                raise serializers.ValidationError(
                    "This borrowing has already been returned."
                )
            book = Book.objects.select_for_update().get(pk=borrowing.book_id)
            borrowing.actual_return_date = date.today()
            borrowing.save(update_fields=["actual_return_date"])

            book.inventory = F("inventory") + 1
            book.save(update_fields=["inventory"])
            book.refresh_from_db(fields=["inventory"])

            borrowing.book = book
            return borrowing
