# SPDX-License-Identifier: Apache-2.0
"""Sample multi-service fixture demonstrating schema contracts and intentional legacy reads."""

from __future__ import annotations


def serialize_order_v2(order: dict) -> dict:
    return {
        "order_id": order["id"],
        "total_cents": order["total_cents"],
        "tax_breakdown": order.get("tax_breakdown", {"vat_cents": 0}),
    }


def serialize_order_v1_legacy(order: dict) -> dict:
    # Intentional backward compatibility: UI hides discount_note, v1 ERP keeps reading it.
    return {
        "order_id": order["id"],
        "total_cents": order["total_cents"],
        "discount_note": order.get("discount_note", ""),
    }
