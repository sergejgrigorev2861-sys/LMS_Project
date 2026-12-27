from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views
from .views import (
    PaymentAPIView,
    PaymentStatusAPIView,
    SubscriptionAPIView,
    payment_cancel,
    payment_success,
)

router = DefaultRouter()
router.register(r'courses', views.CourseViewSet, basename='course')

urlpatterns = [
    path('', include(router.urls)),
    path('lessons/', views.LessonListCreateView.as_view(), name='lesson-list'),
    path('lessons/<int:pk>/', views.LessonRetrieveUpdateDestroyView.as_view(), name='lesson-detail'),
    path('subscribe/', SubscriptionAPIView.as_view(), name='subscribe'),
    path('payments/create/', PaymentAPIView.as_view(), name='payment_create'),
    path('payments/success/', payment_success, name='payment_success'),
    path('payments/cancel/', payment_cancel, name='payment_cancel'),
    path('payments/status/<int:payment_id>/', PaymentStatusAPIView.as_view(), name='payment_status'),
]
