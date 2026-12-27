from urllib.parse import urlparse

from django.core.exceptions import ValidationError


def validate_youtube_link(value):
    if not value:
        return
    parsed = urlparse(value)
    host = parsed.netloc.lower()
    host = host.removeprefix('www.')
    if host not in ('youtube.com', 'youtu.be'):
        raise ValidationError('Ссылка должна вести только на youtube.com')
