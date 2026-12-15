# Triage: registering patients and deciding who is treated next.
# Uses two data structures together:
#   queue    - MinHeap of waiting patients (who is next?)          O(log n)
#   patients - dictionary of ALL patients by id (where is P0005?) O(1)

import time

from ds.heap import MinHeap
from models.patient import Patient

# Keyword -> severity (1 = Critical ... 5 = Minor). The most severe keyword found wins.
SEVERITY_RULES = {
    "unconscious": 1, "cardiac arrest": 1, "chest pain": 1, "not breathing": 1,
    "stroke": 1, "severe bleeding": 1, "heart attack": 1,
    "breathing difficulty": 2, "shortness of breath": 2, "head injury": 2,
    "burn": 2, "seizure": 2, "poison": 2,
    "fracture": 3, "high fever": 3, "vomiting": 3, "abdominal pain": 3, "dehydration": 3,
    "fever": 4, "sprain": 4, "cut": 4, "rash": 4,
    "cough": 5, "cold": 5, "headache": 5,
}


class TriageSystem:
    def __init__(self):
        self.queue = MinHeap()
        self.patients = {}
        self.counter = 0

    # Suggest a severity from the symptom text. Staff can still change it.
    def assign_severity(self, symptoms):
        text = symptoms.lower()
        best = 5
        for keyword in SEVERITY_RULES:
            severity = SEVERITY_RULES[keyword]
            if keyword in text and severity < best:
                best = severity
        return best

    # Create the patient, store it in the dictionary and push it onto the heap.
    def register(self, name, age, symptoms, severity=None):
        self.counter = self.counter + 1
        # 1 -> "P0001"
        pid = "P" + str(self.counter).zfill(4)
        if severity is None:
            severity = self.assign_severity(symptoms)
        p = Patient(pid, name, age, symptoms, severity, self.counter)
        p.log(f"Registered with severity {severity} ({p.label()})")
        self.patients[pid] = p
        self.queue.push(p)
        return p

    # Take the most urgent patient off the heap and start treatment.
    def next_patient(self):
        p = self.queue.pop()
        if p is None:
            return None
        p.status = "treating"
        p.start_time = time.time()
        p.log("Treatment started")
        return p

    # Change a waiting patient's severity and let the heap move them up or down.
    # Returns the old severity so Undo can restore it.
    def update_condition(self, pid, new_severity):
        p = self.search(pid)
        if p is None or p.status != "waiting":
            return None
        old = p.severity
        p.severity = new_severity
        self.queue.update(p)
        p.log(f"Severity changed {old} -> {new_severity}")
        return old

    # Dictionary lookup by id. O(1)
    def search(self, pid):
        pid = pid.upper()
        if pid in self.patients:
            return self.patients[pid]
        return None

    def waiting(self):
        return self.queue.items()

    # Place in the queue = 1 + number of waiting patients more urgent than this one. O(n)
    def position(self, pid):
        p = self.search(pid)
        if p is None or p.status != "waiting":
            return None
        position = 1
        for other in self.queue.items():
            if other < p:
                position = position + 1
        return position

    # Used by Undo: remove a patient from both the dictionary and the heap.
    def unregister(self, pid):
        p = self.search(pid)
        if p is not None:
            del self.patients[p.pid]
            self.queue.remove(p)

    # Used by Undo: put a patient back into the waiting queue.
    def requeue(self, p):
        p.status = "waiting"
        p.start_time = None
        p.log("Returned to waiting queue")
        self.queue.push(p)
