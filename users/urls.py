from django.urls import path
from . import views

urlpatterns = [
    path('users/<int:pk>/', views.UserRetrieveUpdateAPIView.as_view(), name='user-profile'),
    path('payments/', views.PaymentListView.as_view(), name='payment_list'),
]
