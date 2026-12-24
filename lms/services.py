import stripe
from django.conf import settings
from rest_framework.exceptions import APIException

stripe.api_key = settings.STRIPE_SECRET_KEY


class StripeError(APIException):
    status_code = 502
    default_detail = 'Ошибка платежного сервиса Stripe.'
    default_code = 'stripe_error'


def create_product(name: str):
    try:
        return stripe.Product.create(name=name)
    except stripe.error.StripeError as e:
        raise StripeError(f'Не удалось создать продукт: {e}')


def create_price(product_id: str, amount: int):
    try:
        return stripe.Price.create(product=product_id, unit_amount=amount, currency='rub')
    except stripe.error.StripeError as e:
        raise StripeError(f'Не удалось создать цену: {e}')


def create_checkout_session(price_id: str, success_url: str, cancel_url: str):
    try:
        return stripe.checkout.Session.create(
            line_items=[{'price': price_id, 'quantity': 1}],
            mode='payment',
            success_url=success_url,
            cancel_url=cancel_url,
        )
    except stripe.error.StripeError as e:
        raise StripeError(f'Не удалось создать сессию оплаты: {e}')

def retrieve_session(session_id: str):
    try:
        return stripe.checkout.Session.retrieve(session_id)
    except stripe.error.StripeError as e:
        raise StripeError(f'Не удалось получить сессию: {e}')
