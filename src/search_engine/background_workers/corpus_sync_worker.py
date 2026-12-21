from __future__ import annotations

import logging
import threading

from search_engine.datas.models.document_models import CorpusIndexState
from search_engine.infrastructure.middleware.mediator import Mediator
from search_engine.infrastructure.storage.corpus_repository import (
    FileSystemCorpusRepository,
)
from search_engine.services.system_events.events import IndexCorpusCommand


class CorpusIntegritySyncWorker:
    def __init__(
        self,
        state: CorpusIndexState,
        repository: FileSystemCorpusRepository,
        mediator: Mediator,
        logger: logging.Logger,
        poll_interval_seconds: float = 10.0,
    ) -> None:
        self._state = state
        self._repository = repository
        self._mediator = mediator
        self._logger = logger
        self._poll_interval = poll_interval_seconds
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.is_running:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="CorpusIntegritySyncWorker",
            daemon=True,
        )
        self._thread.start()
        self._logger.debug(
            "Started CorpusIntegritySyncWorker (interval=%.1fs)",
            self._poll_interval,
        )

    def stop(self, timeout: float = 2.0) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)
        self._thread = None

    def _run_loop(self) -> None:
        while not self._stop_event.wait(self._poll_interval):
            try:
                live_fp = self._repository.compute_corpus_fingerprint()
                if (
                    self._state.is_initialized
                    and self._state.corpus_fingerprint
                    and live_fp != self._state.corpus_fingerprint
                ):
                    self._logger.warning("Corpus change detected; rebuilding index.")
                    self._mediator.send(IndexCorpusCommand(force_rebuild=True))
            except Exception as exc:
                self._logger.error("CorpusIntegritySyncWorker check failed: %s", exc)
