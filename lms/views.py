from rest_framework import viewsets, generics
from .models import Course, Lesson, Subscription
from .serializers import CourseSerializer, LessonSerializer
from django.shortcuts import render, get_object_or_404
from .permissions import IsModerator, IsNotModerator, IsOwner, IsModeratorOrOwner
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView
from rest_framework.response import Response
from .paginators import StandardResultsSetPagination
from .services import create_product, create_price, create_checkout_session
from users.models import Payment
from django.http import HttpResponse
from .services import retrieve_session
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse
from .tasks import send_course_update_email

# ViewSet для курса (полный CRUD)
class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        if self.request.user.groups.filter(name='Модераторы').exists():
            return Course.objects.all()
        return Course.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsAuthenticated(), IsNotModerator(), IsOwner()]
        elif self.action in ['update', 'partial_update']:
            return [IsAuthenticated(), IsModeratorOrOwner()]
        return [IsAuthenticated(), IsModeratorOrOwner()]

    def perform_update(self, serializer):
        course = serializer.save()
        send_course_update_email.delay(course.id)


# Generic-классы для урока (полный CRUD)
class LessonListCreateView(generics.ListCreateAPIView):
    serializer_class = LessonSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        if self.request.user.groups.filter(name='Модераторы').exists():
            return Lesson.objects.all()
        return Lesson.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        course = serializer.validated_data.get('course')
        if course.owner != self.request.user:
            raise PermissionDenied('Нельзя создавать урок в чужом курсе.')
        serializer.save(owner=self.request.user)

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsNotModerator()]
        return [IsAuthenticated(), IsModeratorOrOwner()]


class LessonRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = LessonSerializer

    def get_queryset(self):
        if self.request.user.groups.filter(name='Модераторы').exists():
            return Lesson.objects.all()
        return Lesson.objects.filter(owner=self.request.user)

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH']:
            return [IsAuthenticated(), IsModeratorOrOwner()]
        elif self.request.method == 'DELETE':
            return [IsAuthenticated(), IsNotModerator(), IsOwner()]
        return [IsAuthenticated(), IsModeratorOrOwner()]


def home(request):
    return render(request, 'lms/home.html')


class SubscriptionAPIView(APIView):
    @extend_schema(
        request={'application/json': {'type': 'object', 'properties': {'course_id': {'type': 'integer'}}}},
        responses={200: OpenApiResponse(description='Подписка добавлена/удалена')},
        description='Подписка или отписка от курса',
    )
    def post(self, request, *args, **kwargs):
        user = request.user
        course_id = request.data.get('course_id')
        course = get_object_or_404(Course, id=course_id)
        sub_item = Subscription.objects.filter(user=user, course=course)

        if sub_item.exists():
            sub_item.delete()
            message = 'Подписка удалена'
        else:
            Subscription.objects.create(user=user, course=course)
            message = 'Подписка добавлена'

        return Response({"message": message})

class PaymentAPIView(APIView):
    @extend_schema(
        request={'application/json': {'type': 'object', 'properties': {'course_id': {'type': 'integer'}}}},
        responses={200: OpenApiResponse(description='Ссылка на оплату')},
        description='Создание платежа через Stripe',
    )
    def post(self, request, *args, **kwargs):
        course_id = request.data.get('course_id')
        course = get_object_or_404(Course, id=course_id)

        product = create_product(name=course.title)
        price = create_price(product_id=product.id, amount=int(course.price * 100))

        success_url = request.build_absolute_uri('/api/payments/success/')
        cancel_url = request.build_absolute_uri('/api/payments/cancel/')
        session = create_checkout_session(
            price_id=price.id,
            success_url=success_url,
            cancel_url=cancel_url,
        )

        Payment.objects.create(
            user=request.user,
            course=course,
            amount=course.price,
            payment_method='transfer',
            payment_url=session.url,
            stripe_product_id=product.id,
            stripe_price_id=price.id,
            stripe_session_id=session.id,
        )

        return Response({'payment_url': session.url})

def payment_success(request):
    return HttpResponse('Оплата прошла успешно!')

def payment_cancel(request):
    return HttpResponse('Оплата отменена.')

class PaymentStatusAPIView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter('payment_id', int, OpenApiParameter.PATH)],
        responses={200: OpenApiResponse(description='Статус платежа')},
        description='Проверка статуса платежа в Stripe',
    )
    def get(self, request, payment_id):
        payment = get_object_or_404(Payment, id=payment_id)
        if not payment.stripe_session_id:
            return Response({'error': 'У платежа нет сессии Stripe'}, status=400)

        session = retrieve_session(payment.stripe_session_id)
        payment.status = session.payment_status
        payment.save()

        return Response({
            'payment_status': session.payment_status,
            'payment_id': payment.id,
        })
