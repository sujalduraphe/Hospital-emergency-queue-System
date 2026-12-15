# Saves and loads everything in MongoDB Atlas (database "hospital_er").
# Collections: patients (one document per patient), resources (one per bed / ICU / ventilator),
# meta (the patient id counter).
# MongoDB only keeps data between runs; while the app runs, the data structures do the work.

import os

from pymongo import MongoClient

from models.patient import patient_from_dict
from models.resource import resource_from_dict
from services.allocator import ResourceAllocator
from services.triage import TriageSystem

FOLDER = os.path.dirname(os.path.abspath(__file__))
# The Atlas connection string is kept in this file, which is not uploaded to GitHub (see .gitignore).
URI_FILE = os.path.join(FOLDER, "mongo_uri.txt")

db = None


def read_uri():
    with open(URI_FILE) as f:
        return f.read().strip()


# Connect once at startup. The ping makes a bad connection fail here, not on the first save.
def connect():
    global db
    if not os.path.exists(URI_FILE):
        raise SystemExit("mongo_uri.txt not found. Put the MongoDB Atlas connection string in it.")
    try:
        client = MongoClient(read_uri(), serverSelectionTimeoutMS=8000)
        client.admin.command("ping")
    except Exception:
        raise SystemExit("Could not connect to MongoDB. Check internet and mongo_uri.txt.")
    db = client["hospital_er"]


# Turn saved documents back into objects.
# The heap is never saved: it is rebuilt by pushing every patient who is still waiting.
def build(counter, patient_list, resource_list):
    triage = TriageSystem()
    triage.counter = counter
    for d in patient_list:
        p = patient_from_dict(d)
        triage.patients[p.pid] = p
        if p.status == "waiting":
            triage.queue.push(p)

    allocator = ResourceAllocator()
    if len(resource_list) == 0:
        allocator.setup_default()
    for d in resource_list:
        r = resource_from_dict(d)
        allocator.add_resource(r.rtype, r.rid, r.occupied_by)
    return triage, allocator


def load():
    connect()
    counter = 0
    meta = db.meta.find_one({"_id": "counter"})
    if meta is not None:
        counter = meta["value"]
    patient_list = list(db.patients.find().sort("arrival_no", 1))
    resource_list = list(db.resources.find().sort("_id", 1))
    return build(counter, patient_list, resource_list)


# Called after every action. upsert=True inserts a document if it is not there yet.
def save(triage, allocator):
    pids = []
    for p in triage.patients.values():
        doc = p.to_dict()
        doc["_id"] = p.pid
        db.patients.replace_one({"_id": p.pid}, doc, upsert=True)
        pids.append(p.pid)
    # Delete patients that no longer exist (removed by Undo).
    db.patients.delete_many({"_id": {"$nin": pids}})

    for r in allocator.resources.values():
        doc = r.to_dict()
        doc["_id"] = r.rid
        db.resources.replace_one({"_id": r.rid}, doc, upsert=True)

    db.meta.replace_one({"_id": "counter"}, {"_id": "counter", "value": triage.counter}, upsert=True)
