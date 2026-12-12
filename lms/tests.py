from django.test import TestCase
from rest_framework.test import APIClient
from .models import Course, Lesson

class CourseAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.course = Course.objects.create(title='Тестовый курс', description='Описание')

    def test_get_courses(self):
        response = self.client.get('/api/courses/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Тестовый курс')

    def test_create_course(self):
        response = self.client.post('/api/courses/', {'title': 'Новый курс', 'description': 'Новое описание'})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Course.objects.count(), 2)

class LessonAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.course = Course.objects.create(title='Тестовый курс')
        self.lesson = Lesson.objects.create(title='Тестовый урок', course=self.course)

    def test_get_lessons(self):
        response = self.client.get('/api/lessons/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Тестовый урок')

    def test_create_lesson(self):
        response = self.client.post('/api/lessons/', {
            'title': 'Новый урок',
            'course': self.course.id
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Lesson.objects.count(), 2)
