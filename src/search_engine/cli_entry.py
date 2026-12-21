from __future__ import annotations

import argparse
import os
import sys

from search_engine.endpoints.cli_runner import run_cli_query, run_cli_verification
from search_engine.endpoints.web_host import launch_web_host
from search_engine.infrastructure.middleware.configuration import EngineSettings
from search_engine.infrastructure.middleware.dependency_injection import (
    add_application_services,
)


def _has_graphical_display() -> bool:
    if sys.platform in ("win32", "darwin"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dsa-search",
        description="DSA Document Search Engine",
    )
    parser.add_argument(
        "--mode",
        choices=("auto", "desktop", "web"),
        default=os.environ.get("SEARCH_MODE", "auto"),
    )
    parser.add_argument("--dataset", default=None)
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--query", default=None)
    parser.add_argument(
        "--strategy",
        choices=("TF_IDF", "BM25", "HYBRID"),
        default="TF_IDF",
    )
    return parser


def run(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    base_settings = EngineSettings.from_env()
    settings = EngineSettings(
        environment=base_settings.environment,
        dataset_path=args.dataset or base_settings.dataset_path,
        host=args.host or base_settings.host,
        port=args.port or base_settings.port,
        log_level=base_settings.log_level,
        enable_background_worker=base_settings.enable_background_worker,
    )

    container = add_application_services(settings)
    container.initialize()

    if args.verify:
        try:
            return run_cli_verification(container)
        finally:
            container.shutdown()

    if args.query is not None:
        try:
            return run_cli_query(container, args.query, args.strategy)
        finally:
            container.shutdown()

    selected_mode = args.mode
    if selected_mode == "auto":
        selected_mode = "desktop" if _has_graphical_display() else "web"

    if selected_mode == "desktop":
        try:
            from search_engine.endpoints.desktop_gui import launch_desktop_gui
        except ImportError as exc:
            container.logger.warning(
                "Tkinter unavailable (%s); starting web mode.",
                exc,
            )
            launch_web_host(container, host=settings.host, port=settings.port)
            return 0

        launch_desktop_gui(container)
        return 0

    launch_web_host(container, host=settings.host, port=settings.port)
    return 0
