from __future__ import annotations

import pytest

from app.services.delivery.handlers.folder_handler import FolderHandler


@pytest.mark.asyncio
async def test_file_copied_to_destination(tmp_path):
    source = tmp_path / "output.csv"
    source.write_text("x", encoding="utf-8")
    result = await FolderHandler().deliver(str(source), str(tmp_path / "dest"))
    assert result.success is True


@pytest.mark.asyncio
async def test_folder_created_if_missing(tmp_path):
    source = tmp_path / "output.csv"
    dest = tmp_path / "dest"
    source.write_text("x", encoding="utf-8")
    await FolderHandler().deliver(str(source), str(dest))
    assert dest.exists()


@pytest.mark.asyncio
async def test_conflict_renamed_with_timestamp(tmp_path):
    source = tmp_path / "output.csv"
    dest = tmp_path / "dest"
    dest.mkdir()
    source.write_text("new", encoding="utf-8")
    (dest / "output.csv").write_text("old", encoding="utf-8")
    result = await FolderHandler().deliver(str(source), str(dest))
    assert result.success is True
    assert list(dest.glob("output_*.csv"))
