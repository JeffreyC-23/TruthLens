import math

from rest_framework import status
from rest_framework.exceptions import Throttled
from rest_framework.response import Response
from rest_framework.views import exception_handler


def throttle_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if isinstance(exc, Throttled):
        wait = math.ceil(exc.wait) if exc.wait is not None else None
        body = {
            'error': 'rate_limit_exceeded',
            'message': 'Too many requests. Please slow down.',
        }
        if wait is not None:
            body['retry_after_seconds'] = wait
            body['message'] = f'Too many requests. Please retry after {wait} seconds.'
        return Response(body, status=status.HTTP_429_TOO_MANY_REQUESTS)
    return response
