# Gives out and takes back beds, ICU slots and ventilators.
# Free resources of each type wait in a FIFO queue (deque): popleft() and append() are both O(1),
# while list.pop(0) would be O(n). A released resource goes to the back, so they are used in rotation.

from collections import deque

from models.resource import Resource, RESOURCE_TYPES, PREFIX

DEFAULT_CAPACITY = {"bed": 10, "icu": 3, "ventilator": 2}


class ResourceAllocator:
    def __init__(self):
        # "ICU-01" -> Resource
        self.resources = {}
        # "icu" -> deque of free ids
        self.free = {}
        for rtype in RESOURCE_TYPES:
            self.free[rtype] = deque()

    def count(self, rtype):
        total = 0
        for r in self.resources.values():
            if r.rtype == rtype:
                total = total + 1
        return total

    # Ids are generated as BED-01, ICU-01, VEN-01 ... when not given.
    def add_resource(self, rtype, rid=None, occupied_by=None):
        if rid is None:
            number = self.count(rtype) + 1
            rid = PREFIX[rtype] + "-" + str(number).zfill(2)
        res = Resource(rid, rtype, occupied_by)
        self.resources[rid] = res
        if res.is_free():
            self.free[rtype].append(rid)

    def setup_default(self):
        for rtype in DEFAULT_CAPACITY:
            for i in range(DEFAULT_CAPACITY[rtype]):
                self.add_resource(rtype)

    # Give the first free resource of this type. Returns None if none is free
    # (the server then uses Dijkstra to find another hospital).
    def allocate(self, patient, rtype):
        if len(self.free[rtype]) == 0:
            return None
        rid = self.free[rtype].popleft()
        self.assign(patient, rid)
        return rid

    # Give back one particular resource. Used when a discharge is undone.
    def allocate_specific(self, patient, rid):
        res = self.resources[rid]
        if not res.is_free():
            return False
        self.free[res.rtype].remove(rid)
        self.assign(patient, rid)
        return True

    # Free a resource and put it at the back of its queue.
    def release(self, rid):
        res = self.resources[rid]
        if res.is_free():
            return
        res.occupied_by = None
        self.free[res.rtype].append(rid)

    def available(self, rtype):
        return len(self.free[rtype])

    def assign(self, patient, rid):
        self.resources[rid].occupied_by = patient.pid
        patient.resource = rid
        patient.log("Assigned " + rid)
