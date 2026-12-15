# Patient record. Each patient keeps their history in a linked list.

import time

from ds.linked_list import LinkedList

SEVERITY_LABELS = {
    1: "Critical",
    2: "Emergency",
    3: "Urgent",
    4: "Less urgent",
    5: "Minor",
}


class Patient:
    def __init__(self, pid, name, age, symptoms, severity, arrival_no):
        self.pid = pid
        self.name = name
        self.age = age
        self.symptoms = symptoms
        self.severity = severity
        # arrival_no breaks ties: with equal severity, the earlier patient goes first.
        self.arrival_no = arrival_no
        self.arrival_time = time.time()
        self.start_time = None
        self.end_time = None
        # waiting -> treating -> discharged (or transferred)
        self.status = "waiting"
        self.resource = None  # id of the assigned bed / ICU / ventilator, e.g. "ICU-01"
        self.history = LinkedList()

    # Defines "<" between two patients, which is what the heap uses to order them.
    # Tuples compare left to right: lower severity number first, then earlier arrival.
    def __lt__(self, other):
        return (self.severity, self.arrival_no) < (other.severity, other.arrival_no)

    def log(self, event):
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        self.history.append(stamp + " - " + event)

    # Seconds between arriving and starting treatment (None if still waiting).
    def wait_time(self):
        if self.start_time is None:
            return None
        return self.start_time - self.arrival_time

    def label(self):
        return SEVERITY_LABELS[self.severity]

    # Convert to a dictionary so it can be saved as a MongoDB document.
    def to_dict(self):
        return {
            "pid": self.pid,
            "name": self.name,
            "age": self.age,
            "symptoms": self.symptoms,
            "severity": self.severity,
            "arrival_no": self.arrival_no,
            "arrival_time": self.arrival_time,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "status": self.status,
            "resource": self.resource,
            "history": self.history.to_list(),
        }


# Rebuild a Patient (and its linked-list history) from a saved MongoDB document.
def patient_from_dict(d):
    p = Patient(d["pid"], d["name"], d["age"], d["symptoms"], d["severity"], d["arrival_no"])
    p.arrival_time = d["arrival_time"]
    p.start_time = d["start_time"]
    p.end_time = d["end_time"]
    p.status = d["status"]
    p.resource = d["resource"]
    for entry in d["history"]:
        p.history.append(entry)
    return p
