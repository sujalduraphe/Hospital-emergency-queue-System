# A bed, ICU slot or ventilator. occupied_by is the patient id using it, or None if free.

RESOURCE_TYPES = ["bed", "icu", "ventilator"]
PREFIX = {"bed": "BED", "icu": "ICU", "ventilator": "VEN"}


class Resource:
    def __init__(self, rid, rtype, occupied_by=None):
        self.rid = rid
        self.rtype = rtype
        self.occupied_by = occupied_by

    def is_free(self):
        return self.occupied_by is None

    def to_dict(self):
        return {"rid": self.rid, "rtype": self.rtype, "occupied_by": self.occupied_by}


def resource_from_dict(d):
    return Resource(d["rid"], d["rtype"], d["occupied_by"])
