# Unit tests for the data structures and core logic (no MongoDB needed).
# Run from the project folder: python3 -m unittest discover tests

import unittest

from ds.graph import Graph
from ds.heap import MinHeap
from ds.linked_list import LinkedList
from ds.stack import Stack
from services.allocator import ResourceAllocator
from services.reports import merge_sort
from services.triage import TriageSystem


class TestHeap(unittest.TestCase):
    def test_pop_order(self):
        h = MinHeap()
        for x in [5, 3, 8, 1, 9, 2]:
            h.push(x)
        result = []
        while not h.is_empty():
            result.append(h.pop())
        self.assertEqual(result, [1, 2, 3, 5, 8, 9])
        self.assertIsNone(h.pop())

    def test_remove(self):
        h = MinHeap()
        items = [[4], [1], [7], [3]]
        for x in items:
            h.push(x)
        h.remove(items[1])
        self.assertEqual(h.pop(), [3])


class TestTriage(unittest.TestCase):
    def test_severity_rules(self):
        t = TriageSystem()
        self.assertEqual(t.assign_severity("Chest pain and fever"), 1)
        self.assertEqual(t.assign_severity("mild cough"), 5)
        self.assertEqual(t.assign_severity("something unknown"), 5)

    # Critical first; equal severity is served in arrival order (b before c).
    def test_priority_and_tie_break(self):
        t = TriageSystem()
        a = t.register("A", 30, "cold", 5)
        b = t.register("B", 40, "fracture", 3)
        c = t.register("C", 50, "fracture", 3)
        d = t.register("D", 60, "chest pain", 1)
        order = []
        for i in range(4):
            order.append(t.next_patient())
        self.assertEqual(order, [d, b, c, a])

    # A patient whose condition gets worse must jump ahead in the queue.
    def test_update_condition_moves_patient_up(self):
        t = TriageSystem()
        t.register("A", 30, "fracture", 3)
        b = t.register("B", 40, "cold", 5)
        t.update_condition(b.pid, 1)
        self.assertIs(t.next_patient(), b)

    def test_unregister(self):
        t = TriageSystem()
        a = t.register("A", 30, "cold", 5)
        t.unregister(a.pid)
        self.assertIsNone(t.next_patient())
        self.assertNotIn(a.pid, t.patients)


class TestAllocator(unittest.TestCase):
    def test_allocate_and_release(self):
        t = TriageSystem()
        allocator = ResourceAllocator()
        allocator.add_resource("icu")
        p1 = t.register("A", 30, "stroke")
        p2 = t.register("B", 30, "stroke")
        rid = allocator.allocate(p1, "icu")
        self.assertEqual(rid, "ICU-01")
        self.assertIsNone(allocator.allocate(p2, "icu"))
        allocator.release(rid)
        self.assertEqual(allocator.allocate(p2, "icu"), "ICU-01")


class TestOthers(unittest.TestCase):
    # The direct road A-B is 4 km, but A-C-B is 1 + 2 = 3 km, so Dijkstra must choose A-C-B.
    def test_dijkstra(self):
        g = Graph()
        g.add_edge("A", "B", 4)
        g.add_edge("A", "C", 1)
        g.add_edge("C", "B", 2)
        dist, prev = g.dijkstra("A")
        self.assertEqual(dist["B"], 3)
        self.assertEqual(g.get_path(prev, "B"), ["A", "C", "B"])

    def test_merge_sort(self):
        self.assertEqual(merge_sort([5, 2, 9, 1]), [1, 2, 5, 9])
        self.assertEqual(merge_sort([5, 2, 9, 1], reverse=True), [9, 5, 2, 1])

    def test_linked_list_and_stack(self):
        ll = LinkedList()
        for x in ["a", "b", "c"]:
            ll.append(x)
        self.assertEqual(ll.to_list(), ["a", "b", "c"])
        s = Stack()
        s.push(1)
        s.push(2)
        self.assertEqual(s.pop(), 2)


if __name__ == "__main__":
    unittest.main()
