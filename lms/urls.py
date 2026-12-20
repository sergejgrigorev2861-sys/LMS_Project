from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views import SubscriptionAPIView

router = DefaultRouter()
router.register(r'courses', views.CourseViewSet, basename='course')

urlpatterns = [
    path('', include(router.urls)),
    path('lessons/', views.LessonListCreateView.as_view(), name='lesson-list'),
    path('lessons/<int:pk>/', views.LessonRetrieveUpdateDestroyView.as_view(), name='lesson-detail'),
    path('subscribe/', SubscriptionAPIView.as_view(), name='subscribe'),
]
