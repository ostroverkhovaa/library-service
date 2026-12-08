from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from books.models import Book
from borrowings.models import Borrowing

BOOKS_URL = reverse("books:book-list")


def sample_book(**params):
    defaults = {
        "title": "Sample Book",
        "author": "Sample Author",
        "cover": "HARD",
        "inventory": 5,
        "daily_fee": "1",
    }
    defaults.update(params)
    return Book.objects.create(**defaults)


def detail_url(book_id):
    return reverse("books:book-detail", args=[book_id])


class UnauthenticatedBookApiTests(APITestCase):
    def test_list_books_allowed(self):
        sample_book()
        res = self.client.get(BOOKS_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_create_book_unauthorized(self):
        payload = {
            "title": "New Book",
            "author": "Author",
            "cover": "SOFT",
            "inventory": 3,
            "daily_fee": "1",
        }
        res = self.client.post(BOOKS_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedBookApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="user@user.com", password="user123"
        )
        self.client.force_authenticate(self.user)

    def test_create_book_forbidden_for_regular_user(self):
        payload = {
            "title": "New Book",
            "author": "Author",
            "cover": "SOFT",
            "inventory": 3,
            "daily_fee": "1",
        }
        res = self.client.post(BOOKS_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminBookApiTests(APITestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            email="admin@admin.com", password="admin123"
        )
        self.client.force_authenticate(self.admin)

    def test_create_book_success(self):
        payload = {
            "title": "Admin Book",
            "author": "Author",
            "cover": "HARD",
            "inventory": 10,
            "daily_fee": "3",
        }
        res = self.client.post(BOOKS_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Book.objects.filter(title="Admin Book").exists())

    def test_delete_book_success(self):
        book = sample_book()
        res = self.client.delete(detail_url(book.id))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_book_with_borrowings_returns_400(self):
        book = sample_book()
        Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=5),
            book=book,
            user=self.admin,
        )
        res = self.client.delete(detail_url(book.id))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Book.objects.filter(id=book.id).exists())
