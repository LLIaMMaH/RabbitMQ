# -*- coding: utf-8 -*-

"""Декларативные очереди Prank BFF в definitions.template.json.

BFF объявляет очереди через aio-pika без аргументов, поэтому definitions
должны содержать те же имена и параметры (durable=true, auto_delete=false,
arguments={}) только в vhost /mc-gateway. Статические bindings к
mc.commands.<server_id> не добавляются: per-server exchange'и динамические,
их связывает сам BFF при старте.
"""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFINITIONS = ROOT / "rabbitmq" / "definitions.template.json"

PRANK_QUEUES = (
    "mc.gateway.prank-results",
    "mc.gateway.prank-cooldown-expired",
)
PRANK_VHOST = "/mc-gateway"


class PrankQueuesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DEFINITIONS.read_text(encoding="utf-8"))
        cls.queues = cls.data["queues"]
        cls.bindings = cls.data["bindings"]

    def test_prank_queues_are_declared_in_mc_gateway(self):
        for queue_name in PRANK_QUEUES:
            with self.subTest(queue=queue_name):
                matches = [q for q in self.queues if q["name"] == queue_name]
                self.assertEqual(len(matches), 1, matches)
                queue = matches[0]
                self.assertEqual(queue["vhost"], PRANK_VHOST)
                self.assertIs(queue["durable"], True)
                self.assertIs(queue["auto_delete"], False)
                self.assertEqual(queue["arguments"], {})

    def test_prank_queues_are_not_declared_in_other_vhosts(self):
        for queue_name in PRANK_QUEUES:
            vhosts = [q["vhost"] for q in self.queues if q["name"] == queue_name]
            with self.subTest(queue=queue_name):
                self.assertEqual(vhosts, [PRANK_VHOST])

    def test_no_static_bindings_for_prank_queues_from_mc_commands(self):
        routing_keys = {"event.prank.result", "event.cooldown.expired"}
        for binding in self.bindings:
            with self.subTest(binding=binding):
                references_prank_queue = (
                    binding.get("destination") in PRANK_QUEUES
                    and binding.get("destination_type") == "queue"
                ) or binding.get("routing_key") in routing_keys
                if not references_prank_queue:
                    continue
                source = binding.get("source", "")
                self.assertFalse(
                    source.startswith("mc.commands."),
                    f"статические bindings от mc.commands.* запрещены: {binding}",
                )


if __name__ == "__main__":
    unittest.main()
