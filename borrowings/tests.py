from datetime import date, timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from books.models import Book
from borrowings.models import Borrowing

BORROWINGS_URL = reverse("borrowings:borrowing-list")


def detail_url(borrowing_id):
    return reverse("borrowings:borrowing-detail", args=[borrowing_id])


def return_url(borrowing_id):
    return reverse(
        "borrowings:borrowing-return-borrowing", args=[borrowing_id]
    )


class BorrowingApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="reader@user.com", password="user123"
        )
        self.other_user = get_user_model().objects.create_user(
            email="other@user.com", password="user123"
        )
        self.admin = get_user_model().objects.create_superuser(
            email="admin@admin.com", password="user123"
        )
        self.book = Book.objects.create(
            title="Test Book",
            author="Author",
            cover="HARD",
            inventory=3,
            daily_fee="1",
        )
        self.client.force_authenticate(self.user)

    @patch("borrowings.views.send_telegram_message")
    def test_create_borrowing_decreases_inventory_and_sends_notification(
        self, mock_send_telegram
    ):
        self.book.title = "Tom & Jerry"
        self.book.save()

        payload = {
            "expected_return_date": date.today() + timedelta(days=7),
            "book": self.book.id,
        }

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(BORROWINGS_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 2)
        mock_send_telegram.assert_called_once()
        sent_text = mock_send_telegram.call_args[0][0]
        self.assertIn("Tom &amp; Jerry", sent_text)

    def test_create_borrowing_zero_inventory_fails(self):
        self.book.inventory = 0
        self.book.save()
        payload = {
            "expected_return_date": date.today() + timedelta(days=5),
            "book": self.book.id,
        }
        res = self.client.post(BORROWINGS_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_regular_user_sees_only_own_borrowings(self):
        Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=5),
            book=self.book,
            user=self.user,
        )
        Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=5),
            book=self.book,
            user=self.other_user,
        )
        res = self.client.get(BORROWINGS_URL)
        self.assertEqual(len(res.data["results"]), 1)

    def test_admin_filter_by_invalid_user_id_returns_400(self):
        self.client.force_authenticate(self.admin)
        res = self.client.get(BORROWINGS_URL, {"user_id": "abc"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filter_borrowings_by_is_active(self):
        active_book = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=5),
            book=self.book,
            user=self.user,
        )
        returned_book = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=5),
            actual_return_date=date.today(),
            book=self.book,
            user=self.user,
        )
        res_active = self.client.get(BORROWINGS_URL, {"is_active": "true"})
        self.assertEqual(len(res_active.data["results"]), 1)
        self.assertEqual(res_active.data["results"][0]["id"], active_book.id)

        res_inactive = self.client.get(BORROWINGS_URL, {"is_active": "false"})
        self.assertEqual(len(res_inactive.data["results"]), 1)
        self.assertEqual(
            res_inactive.data["results"][0]["id"], returned_book.id
        )

    def test_return_borrowing_increases_inventory_and_cannot_return_twice(
            self
    ):
        borrowing = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=5),
            book=self.book,
            user=self.user,
        )
        res = self.client.post(return_url(borrowing.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 4)

        res_second = self.client.post(return_url(borrowing.id))
        self.assertEqual(res_second.status_code, status.HTTP_400_BAD_REQUEST)
