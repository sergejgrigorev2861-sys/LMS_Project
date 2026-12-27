from datetime import timedelta

from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone

from users.models import User

from .models import Course, Subscription


@shared_task
def send_course_update_email(course_id):
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return

    # Проверяем, что курс обновлялся менее 4 часов назад
    if course.updated_at and (timezone.now() - course.updated_at) < timedelta(hours=4):
        subscriptions = Subscription.objects.filter(course=course).select_related('user')
        for sub in subscriptions:
            send_mail(
                subject=f'Обновление курса "{course.title}"',
                message=f'Курс "{course.title}" был обновлён. Проверьте новые материалы!',
                from_email='noreply@lms.com',
                recipient_list=[sub.user.email],
                fail_silently=False,
            )
@shared_task
def deactivate_inactive_users():
    one_month_ago = timezone.now() - timedelta(days=30)
    inactive_users = User.objects.filter(last_login__lt=one_month_ago, is_active=True)
    count = inactive_users.update(is_active=False)
    return f'Заблокировано пользователей: {count}'
