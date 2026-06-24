from __future__ import annotations

from app.services.detection.edi_x12_parser import EDIX12Parser
from app.services.transformation.handlers.common import GenericHandler, write_csv


def edi_records(file_path: str):
    yield from EDIX12Parser().parse(file_path).records


class EDIToCSVHandler(GenericHandler):
    source_reader = staticmethod(edi_records)
    writer = staticmethod(write_csv)
