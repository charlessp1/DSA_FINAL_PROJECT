from __future__ import annotations

from search_engine.infrastructure.middleware.configuration import EngineSettings
from search_engine.infrastructure.middleware.dependency_injection import (
    ApplicationContainer,
    add_application_services,
)


class SearchEngineTestFactory:
    @staticmethod
    def create_container(initialize: bool = True) -> ApplicationContainer:
        settings = EngineSettings(
            environment="Testing",
            enable_background_worker=False,
            log_level="WARNING",
            max_query_length=128,
        )
        container = add_application_services(settings)
        assert container.sync_worker is None
        if initialize:
            container.initialize()
        return container
