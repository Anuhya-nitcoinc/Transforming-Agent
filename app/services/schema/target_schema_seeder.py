from __future__ import annotations

from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.template import TargetTemplate


DEMO_TARGET_SCHEMAS = [
    {
        "schema_name": "wms_notification_csv",
        "display_name": "WMS Notification CSV",
        "description": "Output format for WMS system notifications. 13 fixed columns.",
        "format": "csv",
        "source_format_hint": "ptc_db",
        "fields": [
            {"name": "BARCODE", "type": "string", "position": 0, "required": True, "description": "Primary identifier - maps from line_item_id or production_order_id", "default": None},
            {"name": "BARCODE_TYPE", "type": "integer", "position": 1, "required": True, "description": "Always 1 for WMS barcodes", "default": "1"},
            {"name": "SENDER", "type": "string", "position": 2, "required": True, "description": "Sending system identifier", "default": "WMS"},
            {"name": "REASON_ID", "type": "string", "position": 3, "required": True, "description": "Reason code for the notification - maps from status_code", "default": None},
            {"name": "REASON_NOTE", "type": "string", "position": 4, "required": False, "description": "Descriptive note - maps from product_description or product_code", "default": ""},
            {"name": "DELIVERYNOTE", "type": "string", "position": 5, "required": False, "description": "Delivery reference - maps from po_number or line_item_id", "default": ""},
            {"name": "REPORTER_PHONE", "type": "string", "position": 6, "required": False, "description": "Contact phone - maps from ship_to_phone", "default": ""},
            {"name": "ENTERED_DATE", "type": "date", "position": 7, "required": True, "description": "Entry date in YYYYMMDD format - maps from created_timestamp or order_date", "format": "YYYYMMDD", "default": None},
            {"name": "REPORTER_FIRSTNAME", "type": "string", "position": 8, "required": False, "description": "First name - split from ship_to_name", "default": ""},
            {"name": "REPORTER_LASTNAME", "type": "string", "position": 9, "required": False, "description": "Last name - split from ship_to_name", "default": ""},
            {"name": "REPORTER_EMAIL", "type": "email", "position": 10, "required": False, "description": "Contact email - maps from ship_to_email", "default": ""},
            {"name": "DUE_DATE", "type": "date", "position": 11, "required": False, "description": "Due date in YYYYMMDD format - maps from due_date", "format": "YYYYMMDD", "default": ""},
            {"name": "FLAG", "type": "string", "position": 12, "required": True, "description": "Processing flag - always N for new records", "default": "N"},
        ],
    },
    {
        "schema_name": "shipment_summary_csv",
        "display_name": "Shipment Summary CSV",
        "description": "Flattened output of shipment XML data. One row per shipment line.",
        "format": "csv",
        "source_format_hint": "xml",
        "fields": [
            {"name": "SHIPMENT_ID", "type": "string", "position": 0, "required": True, "description": "Unique shipment line identifier - from SUBNUM", "default": None},
            {"name": "ORDER_NUMBER", "type": "string", "position": 1, "required": False, "description": "Source order number - from ORDNUM", "default": ""},
            {"name": "ORDER_LINE", "type": "string", "position": 2, "required": False, "description": "Order line number - from ORDLIN", "default": ""},
            {"name": "PART_NUMBER", "type": "string", "position": 3, "required": False, "description": "Part/SKU number - from PART_NUM", "default": ""},
            {"name": "DESCRIPTION", "type": "string", "position": 4, "required": False, "description": "Part description - from PRTDSC", "default": ""},
            {"name": "SHIPPED_QTY", "type": "float", "position": 5, "required": False, "description": "Quantity shipped - from SHP_QTY or UNTQTY", "default": "0"},
            {"name": "UNIT_OF_MEASURE", "type": "string", "position": 6, "required": False, "description": "Unit of measure - from STKUOM", "default": ""},
            {"name": "CARRIER", "type": "string", "position": 7, "required": False, "description": "Carrier name - from carrier elements if present", "default": ""},
            {"name": "SHIP_DATE", "type": "date", "position": 8, "required": False, "description": "Ship date in YYYYMMDD - from date elements", "format": "YYYYMMDD", "default": ""},
            {"name": "STATUS", "type": "string", "position": 9, "required": False, "description": "Shipment status", "default": "SHIPPED"},
            {"name": "SOURCE_SYSTEM", "type": "string", "position": 10, "required": False, "description": "Always WMS for this integration", "default": "WMS"},
        ],
    },
    {
        "schema_name": "freight_load_csv",
        "display_name": "Freight Load Tender CSV",
        "description": "Normalized output of EDI X12 204 Load Tender transactions.",
        "format": "csv",
        "source_format_hint": "edi",
        "fields": [
            {"name": "LOAD_ID", "type": "string", "position": 0, "required": True, "description": "Load/shipment ID - from B2 segment", "default": None},
            {"name": "REFERENCE_NUMBER", "type": "string", "position": 1, "required": False, "description": "Internal reference - from L11 segment", "default": ""},
            {"name": "SENDER_ID", "type": "string", "position": 2, "required": False, "description": "Sender identifier - from ISA segment", "default": ""},
            {"name": "RECEIVER_ID", "type": "string", "position": 3, "required": False, "description": "Receiver identifier - from ISA segment", "default": ""},
            {"name": "SHIP_DATE", "type": "date", "position": 4, "required": False, "description": "Pickup date in YYYYMMDD - from G62 segment", "format": "YYYYMMDD", "default": ""},
            {"name": "BILL_TO_NAME", "type": "string", "position": 5, "required": False, "description": "Bill to company - from N1 BT segment", "default": ""},
            {"name": "BILL_TO_ADDRESS", "type": "string", "position": 6, "required": False, "description": "Bill to address - from N3 segment", "default": ""},
            {"name": "BILL_TO_CITY", "type": "string", "position": 7, "required": False, "description": "Bill to city - from N4 segment", "default": ""},
            {"name": "BILL_TO_STATE", "type": "string", "position": 8, "required": False, "description": "Bill to state - from N4 segment", "default": ""},
            {"name": "EQUIPMENT_TYPE", "type": "string", "position": 9, "required": False, "description": "Equipment type - from AT5 segment", "default": ""},
            {"name": "COMMODITY", "type": "string", "position": 10, "required": False, "description": "Commodity description - from L5 segment", "default": ""},
            {"name": "WEIGHT", "type": "float", "position": 11, "required": False, "description": "Total weight - from AT8 segment", "default": "0"},
            {"name": "WEIGHT_UNIT", "type": "string", "position": 12, "required": False, "description": "Weight unit (K=kg, L=lbs) - from AT8 segment", "default": "K"},
            {"name": "NOTES", "type": "string", "position": 13, "required": False, "description": "Any notes - from NTE segment", "default": ""},
            {"name": "ORDER_NUMBER", "type": "string", "position": 14, "required": False, "description": "Purchase order number - from OID segment", "default": ""},
        ],
    },
]

STANDARD_OUTPUT_SCHEMA = DEMO_TARGET_SCHEMAS[0]


async def seed_standard_output_schema(session: AsyncSession) -> list[TargetTemplate]:
    seeded: list[TargetTemplate] = []
    for schema in DEMO_TARGET_SCHEMAS:
        existing = (
            await session.execute(
                text(
                    """
                    SELECT * FROM target_templates
                    WHERE template_definition->>'schema_name' = :schema_name
                    AND template_type = 'system_target'
                    LIMIT 1
                    """
                ),
                {"schema_name": schema["schema_name"]},
            )
        ).mappings().first()
        if existing:
            await session.execute(
                text(
                    """
                    UPDATE target_templates
                    SET template_definition = :template_definition,
                        template_name = :template_name,
                        is_active = true,
                        integration_id = null
                    WHERE id = :id
                    """
                ).bindparams(bindparam("template_definition", type_=JSONB)),
                {
                    "id": existing["id"],
                    "template_definition": schema,
                    "template_name": schema["display_name"],
                },
            )
            seeded.append(existing)
            continue
        template = TargetTemplate(
            integration_id=None,
            template_name=schema["display_name"],
            template_type="system_target",
            template_definition=schema,
            version=1,
            is_active=True,
        )
        session.add(template)
        seeded.append(template)
    await session.commit()
    return seeded
