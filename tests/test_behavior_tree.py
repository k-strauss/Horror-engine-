"""Tests du moteur de Behavior Trees."""
import unittest

from engine.gameplay.behavior_tree import (
    ActionNode, BehaviorTree, ConditionNode, NodeStatus, SelectorNode, SequenceNode,
)


class BehaviorTreeTests(unittest.TestCase):
    def test_sequence_stops_on_failure(self):
        calls = []
        tree = BehaviorTree(SequenceNode([
            ActionNode(lambda context: calls.append("first")),
            ConditionNode(lambda context: False),
            ActionNode(lambda context: calls.append("unreachable")),
        ]))
        self.assertIs(tree.tick({}), NodeStatus.FAILURE)
        self.assertEqual(calls, ["first"])

    def test_selector_tries_next_branch_after_failure(self):
        context = {"mode": "search", "result": None}
        tree = BehaviorTree(SelectorNode([
            SequenceNode([
                ConditionNode(lambda data: data["mode"] == "chase"),
                ActionNode(lambda data: data.__setitem__("result", "chase")),
            ]),
            SequenceNode([
                ConditionNode(lambda data: data["mode"] == "search"),
                ActionNode(lambda data: data.__setitem__("result", "search")),
            ]),
        ]))
        self.assertIs(tree.tick(context), NodeStatus.SUCCESS)
        self.assertEqual(context["result"], "search")

    def test_running_status_propagates(self):
        tree = BehaviorTree(SelectorNode([
            ActionNode(lambda context: NodeStatus.RUNNING),
            ActionNode(lambda context: context.__setitem__("fallback", True)),
        ]))
        context = {}
        self.assertIs(tree.tick(context), NodeStatus.RUNNING)
        self.assertNotIn("fallback", context)

    def test_invalid_children_and_callbacks_are_rejected(self):
        with self.assertRaises(ValueError):
            SequenceNode([])
        with self.assertRaises(TypeError):
            ConditionNode(None)


if __name__ == "__main__":
    unittest.main()
