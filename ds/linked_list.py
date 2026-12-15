# Singly linked list used for each patient's treatment history.
# History is only added at the end and read from start to finish, which is what a linked list does well.

# One entry in the chain: the data and a pointer to the next node.
class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    def __init__(self):
        self.head = None
        # tail points to the last node so append does not have to walk the whole list.
        self.tail = None

    # Add at the end. O(1) because of the tail pointer.
    def append(self, data):
        node = Node(data)
        if self.head is None:
            self.head = node
            self.tail = node
        else:
            self.tail.next = node
            self.tail = node

    # Follow the next pointers from head to the end. O(n)
    def to_list(self):
        result = []
        current = self.head
        while current is not None:
            result.append(current.data)
            current = current.next
        return result
