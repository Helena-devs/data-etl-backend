from functools import wraps
from typing import Callable, TypeVar

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import get_settings

T = TypeVar("T")


def with_retry(
    max_attempts: int | None = None,
    min_wait: int = 1,
    max_wait: int = 10,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator that retries a function on transient failures.

    Uses exponential backoff between attempts.
    """
    settings = get_settings()
    attempts = max_attempts or settings.etl_max_retries

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @retry(
            stop=stop_after_attempt(attempts),
            wait=wait_exponential(multiplier=settings.etl_retry_delay_seconds, min=min_wait, max=max_wait),
            retry=retry_if_exception_type((ConnectionError, TimeoutError, OSError)),
            reraise=True,
        )
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            return func(*args, **kwargs)

        return wrapper

    return decorator
