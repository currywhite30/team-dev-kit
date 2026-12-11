# SPDX-License-Identifier: Apache-2.0
"""Sample CLI consumer coupled to order_api v2 schema."""

from __future__ import annotations


def format_order_summary(payload: dict) -> str:
    tax = payload["tax_breakdown"]["vat_cents"]
    return f"Order {payload['order_id']}: total={payload['total_cents']}c (vat={tax}c)"
