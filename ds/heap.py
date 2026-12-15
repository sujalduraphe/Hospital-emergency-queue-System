# Min-heap (priority queue) used for the emergency waiting queue.
# The smallest item is always at index 0. For patients, "smallest" means most urgent
# (see Patient.__lt__ in models/patient.py).
# The tree is stored in a plain list: parent of i = (i - 1) // 2, children = 2i + 1 and 2i + 2.
class MinHeap:
    def __init__(self):
        self.data = []

    def is_empty(self):
        return len(self.data) == 0

    # Add an item at the end, then move it up to its correct place. O(log n)
    def push(self, item):
        self.data.append(item)
        self.sift_up(len(self.data) - 1)

    # Remove and return the most urgent item. O(log n)
    # The top is swapped with the last item first, because removing from the end of a list is O(1).
    def pop(self):
        if self.is_empty():
            return None
        last = len(self.data) - 1
        self.swap(0, last)
        item = self.data.pop()
        if not self.is_empty():
            self.sift_down(0)
        return item

    # Re-position an item after its priority changed (patient got better or worse).
    # find() is O(n), the sifting is O(log n), so update is O(n) overall.
    def update(self, item):
        i = self.find(item)
        if i == -1:
            return
        self.sift_up(i)
        self.sift_down(self.find(item))

    # Remove any item, not just the top. Used when a registration is undone.
    def remove(self, item):
        i = self.find(item)
        if i == -1:
            return
        last = len(self.data) - 1
        self.swap(i, last)
        self.data.pop()
        if i < len(self.data):
            moved = self.data[i]
            self.sift_up(i)
            self.sift_down(self.find(moved))

    # Copy of the list in heap order (only the first item is guaranteed to be the smallest).
    def items(self):
        return list(self.data)

    # Linear search for the exact same object ("is", not "=="). O(n)
    def find(self, item):
        for i in range(len(self.data)):
            if self.data[i] is item:
                return i
        return -1

    # Swap the item with its parent while it is smaller. Moves up one level per step, so O(log n).
    def sift_up(self, i):
        while i > 0:
            parent = (i - 1) // 2
            if self.data[i] < self.data[parent]:
                self.swap(i, parent)
                i = parent
            else:
                break

    # Swap the item with its smaller child until both children are bigger. O(log n)
    # The smaller child must go up, otherwise the heap rule would break for the other child.
    def sift_down(self, i):
        n = len(self.data)
        while True:
            smallest = i
            left = 2 * i + 1
            right = 2 * i + 2
            if left < n and self.data[left] < self.data[smallest]:
                smallest = left
            if right < n and self.data[right] < self.data[smallest]:
                smallest = right
            if smallest == i:
                break
            self.swap(i, smallest)
            i = smallest

    def swap(self, i, j):
        temp = self.data[i]
        self.data[i] = self.data[j]
        self.data[j] = temp
