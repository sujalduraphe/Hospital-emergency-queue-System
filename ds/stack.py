# Stack (last in, first out) used for Undo.
# Every action is pushed, and Undo pops the most recent one first.
# The end of a Python list is the top, so push and pop are O(1).

class Stack:
    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)

    def pop(self):
        if self.is_empty():
            return None
        return self.items.pop()

    def is_empty(self):
        return len(self.items) == 0
