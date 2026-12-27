from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import User


class UserAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpassword123'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_profile(self):
        response = self.client.get(f'/api/users/{self.user.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'test@example.com')

    def test_update_profile(self):
        response = self.client.patch(f'/api/users/{self.user.id}/', {'first_name': 'Новое'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_register_user(self):
        self.client.force_authenticate(user=None)
        response = self.client.post('/api/register/', {
            'email': 'new@example.com',
            'username': 'newuser',
            'password': 'newpassword123'
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_register_without_password(self):
        self.client.force_authenticate(user=None)
        response = self.client.post('/api/register/', {
            'email': 'nopass@example.com',
            'username': 'nopass'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_user_str(self):
        self.assertEqual(str(self.user), 'test@example.com')
