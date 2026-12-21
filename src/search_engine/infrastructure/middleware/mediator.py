from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Generic, TypeVar

TResponse = TypeVar("TResponse")
TRequest = TypeVar("TRequest", bound="IRequest[Any]")


class IRequest(ABC, Generic[TResponse]):
    pass


class IRequestHandler(ABC, Generic[TRequest, TResponse]):
    @abstractmethod
    def handle(self, request: TRequest) -> TResponse:
        raise NotImplementedError


class IPipelineBehavior(ABC):
    @abstractmethod
    def handle(
        self,
        request: IRequest[TResponse],
        next_delegate: Callable[[], TResponse],
    ) -> TResponse:
        raise NotImplementedError


class Mediator:
    def __init__(self, behaviors: list[IPipelineBehavior] | None = None) -> None:
        self._handlers: dict[type[Any], IRequestHandler[Any, Any]] = {}
        self._behaviors: list[IPipelineBehavior] = list(behaviors or [])

    def register_handler(
        self,
        request_type: type[TRequest],
        handler: IRequestHandler[TRequest, TResponse],
    ) -> None:
        self._handlers[request_type] = handler

    def send(self, request: IRequest[TResponse]) -> TResponse:
        req_type = type(request)
        handler = self._handlers.get(req_type)
        if handler is None:
            raise KeyError(f"No handler registered for {req_type.__name__}")

        def invoke_target() -> TResponse:
            return handler.handle(request)

        pipeline: Callable[[], TResponse] = invoke_target
        for behavior in reversed(self._behaviors):
            current_behavior = behavior
            downstream = pipeline

            def make_step(
                b: IPipelineBehavior = current_behavior,
                nxt: Callable[[], TResponse] = downstream,
            ) -> TResponse:
                return b.handle(request, nxt)

            pipeline = make_step

        return pipeline()
