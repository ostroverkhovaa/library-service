from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

CREATE_USER_URL = reverse("user:create")
TOKEN_URL = reverse("user:token_obtain_pair")
ME_URL = reverse("user:manage")


class PublicUserApiTests(APITestCase):
    def test_create_user_success(self):
        payload = {
            "email": "newuser@user.com",
            "first_name": "John",
            "last_name": "Doe",
            "password": "LibPass123",
        }
        res = self.client.post(CREATE_USER_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        user = get_user_model().objects.get(email=payload["email"])
        self.assertTrue(user.check_password(payload["password"]))

    def test_create_user_with_weak_password_fails(self):
        payload = {
            "email": "weak@test.com",
            "password": "12345",
        }
        res = self.client.post(CREATE_USER_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_obtain_jwt_token_success(self):
        get_user_model().objects.create_user(
            email="tokenuser@user.com", password="LibPass123"
        )
        res = self.client.post(
            TOKEN_URL, {
                "email": "tokenuser@user.com", "password": "LibPass123"
            }
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)


class PrivateUserApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="me@user.com",
            first_name="Jane",
            last_name="Doe",
            password="LibPass123",
        )
        self.client.force_authenticate(self.user)

    def test_retrieve_profile_success(self):
        res = self.client.get(ME_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["email"], self.user.email)

    def test_update_profile_success(self):
        res = self.client.patch(ME_URL, {"first_name": "UpdatedName"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "UpdatedName")
