from __future__ import annotations

import logging
from dataclasses import dataclass

from search_engine.background_workers.corpus_sync_worker import (
    CorpusIntegritySyncWorker,
)
from search_engine.datas.models.document_models import CorpusIndexState
from search_engine.infrastructure.middleware.configuration import EngineSettings
from search_engine.infrastructure.middleware.logging_config import configure_logging
from search_engine.infrastructure.middleware.mediator import Mediator
from search_engine.infrastructure.middleware.pipeline_behaviors import (
    CorpusReadyPipelineBehavior,
    TelemetryPipelineBehavior,
    ValidationPipelineBehavior,
)
from search_engine.infrastructure.storage.corpus_repository import (
    FileSystemCorpusRepository,
)
from search_engine.services.event_handlers.autocomplete_handler import (
    AutocompleteHandler,
)
from search_engine.services.event_handlers.autocorrect_handler import (
    AutocorrectAnalyzer,
    AutocorrectHandler,
)
from search_engine.services.event_handlers.index_corpus_handler import (
    GetCorpusStatsHandler,
    IndexCorpusHandler,
)
from search_engine.services.event_handlers.ranking_strategies import (
    HybridPhraseRankingStrategy,
    NormalizedTfIdfRankingStrategy,
    OkapiBm25RankingStrategy,
    WindowSnippetGenerator,
)
from search_engine.services.event_handlers.search_handler import (
    GetDocumentDetailHandler,
    RunStandardSuiteHandler,
    UnifiedSearchHandler,
)
from search_engine.services.interfaces.contracts import IRankingStrategy
from search_engine.services.system_events.events import (
    AutocompleteQuery,
    AutocorrectQuery,
    GetCorpusStatsQuery,
    GetDocumentDetailQuery,
    IndexCorpusCommand,
    RunStandardSuiteQuery,
    UnifiedSearchQuery,
)


@dataclass(slots=True)
class ApplicationContainer:
    settings: EngineSettings
    logger: logging.Logger
    state: CorpusIndexState
    repository: FileSystemCorpusRepository
    mediator: Mediator
    sync_worker: CorpusIntegritySyncWorker | None

    def initialize(self) -> None:
        res = self.mediator.send(IndexCorpusCommand(force_rebuild=False))
        if not res.is_success:
            raise RuntimeError(f"Failed to index corpus on startup: {res.error}")
        if self.sync_worker is not None and self.settings.enable_background_worker:
            self.sync_worker.start()

    def shutdown(self) -> None:
        if self.sync_worker is not None:
            self.sync_worker.stop()


def add_application_services(
    settings: EngineSettings | None = None,
) -> ApplicationContainer:
    cfg = settings or EngineSettings.from_env()
    cfg.validate_on_start()

    logger = configure_logging(cfg.log_level)
    state = CorpusIndexState()
    repository = FileSystemCorpusRepository(cfg.dataset_path)

    snippets = WindowSnippetGenerator()
    tfidf_strategy = NormalizedTfIdfRankingStrategy(snippets)
    bm25_strategy = OkapiBm25RankingStrategy(snippet_generator=snippets)
    hybrid_strategy = HybridPhraseRankingStrategy(snippets)
    strategies: list[IRankingStrategy] = [
        tfidf_strategy,
        bm25_strategy,
        hybrid_strategy,
    ]

    autocorrect_analyzer = AutocorrectAnalyzer(state)

    behaviors = [
        TelemetryPipelineBehavior(logger),
        ValidationPipelineBehavior(cfg),
        CorpusReadyPipelineBehavior(state),
    ]
    mediator = Mediator(behaviors=behaviors)

    mediator.register_handler(
        IndexCorpusCommand,
        IndexCorpusHandler(state, repository, logger),
    )
    mediator.register_handler(
        GetCorpusStatsQuery,
        GetCorpusStatsHandler(state),
    )
    mediator.register_handler(
        UnifiedSearchQuery,
        UnifiedSearchHandler(state, strategies, autocorrect_analyzer),
    )
    mediator.register_handler(
        AutocompleteQuery,
        AutocompleteHandler(state),
    )
    mediator.register_handler(
        AutocorrectQuery,
        AutocorrectHandler(autocorrect_analyzer),
    )
    mediator.register_handler(
        GetDocumentDetailQuery,
        GetDocumentDetailHandler(state, strategies),
    )
    mediator.register_handler(
        RunStandardSuiteQuery,
        RunStandardSuiteHandler(state, tfidf_strategy, autocorrect_analyzer),
    )

    worker: CorpusIntegritySyncWorker | None = None
    if cfg.environment != "Testing" and cfg.enable_background_worker:
        worker = CorpusIntegritySyncWorker(
            state=state,
            repository=repository,
            mediator=mediator,
            logger=logger,
            poll_interval_seconds=cfg.worker_poll_seconds,
        )

    return ApplicationContainer(
        settings=cfg,
        logger=logger,
        state=state,
        repository=repository,
        mediator=mediator,
        sync_worker=worker,
    )
