from __future__ import annotations

import hashlib
import os
import sys
import zipfile
from pathlib import Path

from search_engine.datas.models.document_models import RawCorpusDocument
from search_engine.infrastructure.security.error_handling import CorpusNotFoundError
from search_engine.services.dsa.sorting import merge_sort


def _find_enclosing_zip_archive() -> Path | None:
    for parent in Path(__file__).resolve().parents:
        if parent.is_file() and zipfile.is_zipfile(parent):
            return parent
    return None


def resolve_default_dataset_dir(configured_path: str | None = None) -> Path | None:
    candidates: list[Path] = []

    if configured_path:
        p = Path(configured_path).expanduser().resolve()
        if p.is_dir() and any(p.glob("*.txt")):
            return p
        raise CorpusNotFoundError(
            f"Dataset path does not contain .txt files: {p}"
        )

    env_path = os.environ.get("SEARCH_DATASET_PATH")
    if env_path:
        candidates.append(Path(env_path).expanduser().resolve())

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "dataset" / "docs")

    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates.append(exe_dir / "dataset" / "docs")
        candidates.append(exe_dir.parent / "dataset" / "docs")

    for anc in Path(__file__).resolve().parents:
        if anc.is_dir():
            candidates.append(anc / "dataset" / "docs")

    candidates.append(Path.cwd() / "dataset" / "docs")
    candidates.append(Path("/app/dataset/docs"))

    for path in candidates:
        if path.is_dir() and any(path.glob("*.txt")):
            return path

    if _find_enclosing_zip_archive() is not None:
        return None

    searched = ", ".join(str(p) for p in candidates[:8])
    raise CorpusNotFoundError(
        f"Could not locate dataset/docs directory. Searched: {searched}"
    )


class FileSystemCorpusRepository:
    def __init__(self, dataset_dir: str | Path | None = None) -> None:
        self._dataset_dir = resolve_default_dataset_dir(
            str(dataset_dir) if dataset_dir is not None else None
        )
        self._zip_archive = (
            _find_enclosing_zip_archive() if self._dataset_dir is None else None
        )

    @property
    def dataset_dir(self) -> Path:
        if self._dataset_dir is not None:
            return self._dataset_dir
        assert self._zip_archive is not None
        return self._zip_archive / "dataset" / "docs"

    def _iter_raw_entries(self) -> list[tuple[str, bytes, str]]:
        if self._dataset_dir is not None:
            txt_files = merge_sort(
                self._dataset_dir.glob("*.txt"), key=lambda p: p.name
            )
            if not txt_files:
                raise CorpusNotFoundError(f"No .txt files found in {self._dataset_dir}")
            return [(p.name, p.read_bytes(), str(p)) for p in txt_files]

        if self._zip_archive is not None:
            with zipfile.ZipFile(self._zip_archive, "r") as zf:
                doc_names = merge_sort(
                    (
                        name
                        for name in zf.namelist()
                        if name.startswith("dataset/docs/") and name.endswith(".txt")
                    ),
                    key=lambda s: s,
                )
                if not doc_names:
                    raise CorpusNotFoundError(
                        f"No embedded dataset/docs/*.txt found in {self._zip_archive}"
                    )
                return [
                    (
                        Path(arc_name).name,
                        zf.read(arc_name),
                        f"{self._zip_archive}!/{arc_name}",
                    )
                    for arc_name in doc_names
                ]

        raise CorpusNotFoundError("No dataset directory configured.")

    def compute_corpus_fingerprint(self) -> str:
        entries = self._iter_raw_entries()
        agg = hashlib.sha256()
        for file_name, raw_bytes, _ in entries:
            agg.update(file_name.encode("utf-8"))
            agg.update(b"\x00")
            agg.update(raw_bytes)
            agg.update(b"\x00")
        return agg.hexdigest()

    def load_all_documents(self) -> tuple[list[RawCorpusDocument], str]:
        entries = self._iter_raw_entries()
        documents: list[RawCorpusDocument] = []
        agg = hashlib.sha256()

        for file_name, raw_bytes, location in entries:
            file_sha = hashlib.sha256(raw_bytes).hexdigest()
            agg.update(file_name.encode("utf-8"))
            agg.update(b"\x00")
            agg.update(raw_bytes)
            agg.update(b"\x00")

            raw_text = raw_bytes.decode("utf-8")
            non_empty_lines = [
                line.strip() for line in raw_text.splitlines() if line.strip()
            ]
            title = non_empty_lines[0] if non_empty_lines else Path(file_name).stem

            documents.append(
                RawCorpusDocument(
                    doc_id=file_name,
                    title=title,
                    raw_content=raw_text,
                    file_path=location,
                    sha256_hex=file_sha,
                )
            )

        return documents, agg.hexdigest()
