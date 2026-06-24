from __future__ import annotations

import pytest

from app.services.schema.target_schema_seeder import DEMO_TARGET_SCHEMAS, STANDARD_OUTPUT_SCHEMA, seed_standard_output_schema


class Result:
    def __init__(self, value=None):
        self.value = value
    def mappings(self):
        return self
    def first(self):
        return self.value
    def scalar_one_or_none(self):
        return self.value


class FakeSession:
    def __init__(self, existing=None):
        self.existing = existing
        self.added = []
        self.executed = []
        self.commits = 0
    async def execute(self, statement, params=None):
        self.executed.append((statement, params))
        return Result(self.existing)
    def add(self, value):
        self.added.append(value)
    async def commit(self):
        self.commits += 1
    async def refresh(self, value):
        return None


@pytest.mark.asyncio
async def test_standard_schema_seeded_on_startup():
    session = FakeSession()
    await seed_standard_output_schema(session)
    assert len(session.added) == 3


@pytest.mark.asyncio
async def test_seeder_does_not_duplicate_on_second_run():
    existing = {"id": "00000000-0000-0000-0000-000000000000"}
    session = FakeSession(existing=existing)
    result = await seed_standard_output_schema(session)
    assert result == [existing, existing, existing]
    assert session.added == []


def test_schema_has_13_fields():
    assert len(STANDARD_OUTPUT_SCHEMA["fields"]) == 13


def test_three_demo_schemas_are_defined():
    assert [schema["schema_name"] for schema in DEMO_TARGET_SCHEMAS] == [
        "wms_notification_csv",
        "shipment_summary_csv",
        "freight_load_csv",
    ]
