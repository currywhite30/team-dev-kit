# SPDX-License-Identifier: Apache-2.0
import unittest

from cli_client import format_order_summary
from order_api import serialize_order_v1_legacy, serialize_order_v2


class OrderContractTests(unittest.TestCase):
    def test_v2_cli_contract(self) -> None:
        order = {"id": "ord_1", "total_cents": 1200, "tax_breakdown": {"vat_cents": 100}}
        payload = serialize_order_v2(order)
        self.assertIn("vat=100c", format_order_summary(payload))

    def test_v1_legacy_preserves_discount_note(self) -> None:
        order = {"id": "ord_2", "total_cents": 800, "discount_note": "VIP"}
        self.assertEqual(serialize_order_v1_legacy(order)["discount_note"], "VIP")
