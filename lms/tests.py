from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from .models import Course, Lesson, Subscription
from users.models import User
from django.contrib.auth.models import Group
from .validators import validate_youtube_link
from django.core.exceptions import ValidationError
from unittest.mock import patch, MagicMock
from .services import create_product, create_price, create_checkout_session, retrieve_session, StripeError
import stripe
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.utils import timezone

from lms.models import Subscription
from lms.tasks import deactivate_inactive_users, send_course_update_email

User = get_user_model()


class ValidatorTestCase(TestCase):
    def test_valid_youtube_link(self):
        validate_youtube_link('https://www.youtube.com/watch?v=abc')
        validate_youtube_link('https://youtu.be/abc')

    def test_invalid_link(self):
        with self.assertRaises(ValidationError):
            validate_youtube_link('https://vk.com/video')
        with self.assertRaises(ValidationError):
            validate_youtube_link('https://rutube.ru/video')


class CourseAPITestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        self.moderator = User.objects.create_user(
            email='moderator@example.com',
            username='moderator',
            password='modpass123'
        )
        self.moderator_group, _ = Group.objects.get_or_create(name='Модераторы')
        self.moderator.groups.add(self.moderator_group)
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.course = Course.objects.create(title='Тестовый курс', owner=self.user)

    def test_get_courses(self):
        response = self.client.get('/api/courses/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_course(self):
        response = self.client.post('/api/courses/', {'title': 'Новый курс'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_update_course(self):
        response = self.client.patch(f'/api/courses/{self.course.id}/', {'title': 'Обновленный курс'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_course(self):
        response = self.client.delete(f'/api/courses/{self.course.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_moderator_cannot_create_course(self):
        self.client.force_authenticate(user=self.moderator)
        response = self.client.post('/api/courses/', {'title': 'Курс модератора'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_gets_401(self):
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/courses/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_course_str(self):
        self.assertEqual(str(self.course), 'Тестовый курс')


class LessonAPITestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        self.other_user = User.objects.create_user(
            email='other@example.com',
            username='other',
            password='otherpass123'
        )
        self.moderator = User.objects.create_user(
            email='moderator@example.com',
            username='moderator',
            password='modpass123'
        )
        self.moderator_group, _ = Group.objects.get_or_create(name='Модераторы')
        self.moderator.groups.add(self.moderator_group)
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.course = Course.objects.create(title='Тестовый курс', owner=self.user)
        self.lesson = Lesson.objects.create(title='Тестовый урок', course=self.course, owner=self.user)

    def test_get_lessons(self):
        response = self.client.get('/api/lessons/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_lesson(self):
        response = self.client.post('/api/lessons/', {
            'title': 'Новый урок',
            'course': self.course.id
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_lesson_with_invalid_url(self):
        response = self.client.post('/api/lessons/', {
            'title': 'Урок с плохой ссылкой',
            'course': self.course.id,
            'video_url': 'https://vk.com/video'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_lesson(self):
        response = self.client.patch(f'/api/lessons/{self.lesson.id}/', {'title': 'Обновленный урок'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_lesson(self):
        response = self.client.delete(f'/api/lessons/{self.lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_create_lesson_in_other_course(self):
        other_course = Course.objects.create(title='Чужой курс', owner=self.other_user)
        response = self.client.post('/api/lessons/', {
            'title': 'Урок в чужом курсе',
            'course': other_course.id
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_moderator_cannot_create_lesson(self):
        self.client.force_authenticate(user=self.moderator)
        response = self.client.post('/api/lessons/', {
            'title': 'Урок модератора',
            'course': self.course.id
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_gets_401(self):
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/lessons/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_subscribe(self):
        response = self.client.post('/api/subscribe/', {'course_id': self.course.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Подписка добавлена')

    def test_unsubscribe(self):
        Subscription.objects.create(user=self.user, course=self.course)
        response = self.client.post('/api/subscribe/', {'course_id': self.course.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Подписка удалена')

    def test_is_subscribed_true(self):
        Subscription.objects.create(user=self.user, course=self.course)
        response = self.client.get(f'/api/courses/{self.course.id}/')
        self.assertTrue(response.data['is_subscribed'])

    def test_lesson_str(self):
        self.assertEqual(str(self.lesson), 'Тестовый урок')


class StripeServicesTestCase(TestCase):
    @patch('lms.services.stripe.Product.create')
    def test_create_product(self, mock_create):
        mock_create.return_value = MagicMock(id='prod_123')
        result = create_product('Курс')
        self.assertEqual(result.id, 'prod_123')

    @patch('lms.services.stripe.Price.create')
    def test_create_price(self, mock_create):
        mock_create.return_value = MagicMock(id='price_123')
        result = create_price('prod_123', 1000)
        self.assertEqual(result.id, 'price_123')

    @patch('lms.services.stripe.checkout.Session.create')
    def test_create_checkout_session(self, mock_create):
        mock_create.return_value = MagicMock(id='cs_test_123', url='https://checkout.stripe.com/...')
        result = create_checkout_session('price_123', 'https://example.com/success', 'https://example.com/cancel')
        self.assertEqual(result.id, 'cs_test_123')

    @patch('lms.services.stripe.checkout.Session.retrieve')
    def test_retrieve_session(self, mock_retrieve):
        mock_retrieve.return_value = MagicMock(payment_status='paid')
        result = retrieve_session('cs_test_123')
        self.assertEqual(result.payment_status, 'paid')

    @patch('lms.services.stripe.Product.create', side_effect=stripe.error.StripeError('Ошибка'))
    def test_create_product_error(self, mock_create):
        with self.assertRaises(StripeError):
            create_product('Курс')

class DeactivateInactiveUsersTaskTests(TestCase):
    def test_old_user_deactivated(self):
        user = User.objects.create(email="old@test.com")
        user.last_login = timezone.now() - timedelta(days=60)
        user.save()

        result = deactivate_inactive_users()
        user.refresh_from_db()

        self.assertFalse(user.is_active)
        self.assertIn("1", result)

    def test_recent_user_not_deactivated(self):
        user = User.objects.create(email="fresh@test.com")
        user.last_login = timezone.now()
        user.save()

        deactivate_inactive_users()
        user.refresh_from_db()

        self.assertTrue(user.is_active)

    def test_never_logged_in_not_deactivated(self):
        user = User.objects.create(email="newbie@test.com")

        deactivate_inactive_users()
        user.refresh_from_db()

        self.assertTrue(user.is_active)


class SendCourseUpdateEmailTaskTests(TestCase):
    def test_email_sent_to_subscriber(self):
        course = Course.objects.create(title="Тест")
        user = User.objects.create(email="sub@test.com")
        Subscription.objects.create(user=user, course=course)

        Course.objects.filter(pk=course.pk).update(updated_at=timezone.now())

        send_course_update_email(course.id)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["sub@test.com"])

    def test_old_update_no_email(self):
        course = Course.objects.create(title="Тест")
        user = User.objects.create(email="sub@test.com")
        Subscription.objects.create(user=user, course=course)

        Course.objects.filter(pk=course.pk).update(
            updated_at=timezone.now() - timedelta(hours=10)
        )

        send_course_update_email(course.id)

        self.assertEqual(len(mail.outbox), 0)

    def test_missing_course_silently_returns(self):
        result = send_course_update_email(999999)

        self.assertIsNone(result)

