from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


class SearchEngineError(Exception):
    pass


class InvalidConfigurationError(SearchEngineError):
    pass


class CorpusNotFoundError(SearchEngineError):
    pass


class StrategyNotRegisteredError(SearchEngineError):
    pass


@dataclass(frozen=True, slots=True)
class Result(Generic[T]):
    is_success: bool
    status_code: int
    error: str | None = None
    value: T | None = None

    @classmethod
    def success(cls, value: T | None = None, status_code: int = 200) -> Result[T]:
        return cls(is_success=True, status_code=status_code, error=None, value=value)

    @classmethod
    def failure(cls, error: str, status_code: int = 400) -> Result[T]:
        return cls(is_success=False, status_code=status_code, error=error, value=None)
