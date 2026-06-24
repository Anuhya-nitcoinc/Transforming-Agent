from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class EDIParseResult:
    records: list[dict]
    segments: list[list[str]]


class EDIX12Parser:
    def parse(self, file_path: str) -> EDIParseResult:
        text = open(file_path, "r", encoding="utf-8", errors="replace").read()
        segments = [segment.split("*") for segment in text.replace("\n", "").split("~") if segment.strip()]
        base: dict[str, str] = {}
        current_n1 = None
        for elements in segments:
            segment_id = elements[0].strip()
            if segment_id == "ISA":
                base.update(
                    sender_id=self._get(elements, 6),
                    receiver_id=self._get(elements, 8),
                    date=self._get(elements, 9),
                    time=self._get(elements, 10),
                )
            elif segment_id == "GS":
                base.update(functional_id=self._get(elements, 1), sender=self._get(elements, 2), receiver=self._get(elements, 3))
            elif segment_id == "ST":
                base["transaction_type"] = self._get(elements, 1)
            elif segment_id == "B2":
                base.update(shipment_id=self._get(elements, 5), weight_qualifier=self._get(elements, 7))
            elif segment_id == "B2A":
                base.update(purpose_code=self._get(elements, 1), type_code=self._get(elements, 2))
            elif segment_id == "L11":
                base.update(reference=self._get(elements, 1), reference_qualifier=self._get(elements, 2))
            elif segment_id == "G62":
                base.update(date_qualifier=self._get(elements, 1), date_value=self._get(elements, 2), time_qualifier=self._get(elements, 3), time_value=self._get(elements, 4))
            elif segment_id == "N1":
                current_n1 = self._get(elements, 1)
                if current_n1 == "BT":
                    base["bill_to_name"] = self._get(elements, 2)
                elif current_n1 == "SF":
                    base["ship_from_name"] = self._get(elements, 2)
            elif segment_id == "N3" and current_n1 == "BT":
                base["bill_to_address"] = self._get(elements, 1)
            elif segment_id == "N4" and current_n1 == "BT":
                base.update(bill_to_city=self._get(elements, 1), bill_to_state=self._get(elements, 2), bill_to_zip=self._get(elements, 3))
            elif segment_id == "NTE":
                base.update(note_qualifier=self._get(elements, 1), note=self._get(elements, 2))
            elif segment_id == "AT5":
                base["equipment_type"] = self._get(elements, 3)
            elif segment_id == "OID":
                base.update(order_number=self._get(elements, 1), master_bill=self._get(elements, 2))
            elif segment_id == "L5":
                base.update(lading_line_item_number=self._get(elements, 1), description=self._get(elements, 2))
            elif segment_id == "AT8":
                base.update(weight_qualifier=self._get(elements, 1), weight_unit=self._get(elements, 2), weight=self._get(elements, 3))
        record = {
            "shipment_id": base.get("shipment_id", ""),
            "sender_id": base.get("sender_id", ""),
            "receiver_id": base.get("receiver_id", ""),
            "date": base.get("date_value") or base.get("date", ""),
            "reference": base.get("reference", ""),
            "note": base.get("note", ""),
            "bill_to_name": base.get("bill_to_name", ""),
            "bill_to_address": base.get("bill_to_address", ""),
            "bill_to_city": base.get("bill_to_city", ""),
            "bill_to_state": base.get("bill_to_state", ""),
            "bill_to_zip": base.get("bill_to_zip", ""),
            "description": base.get("description", ""),
            "weight": base.get("weight", ""),
            "order_number": base.get("order_number", ""),
        }
        return EDIParseResult([record], segments)

    def _get(self, elements: list[str], index: int) -> str:
        return elements[index].strip() if index < len(elements) else ""
