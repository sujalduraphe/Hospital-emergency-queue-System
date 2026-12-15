# Website server for the Hospital Emergency Queue (Python standard library only).
# It serves the page in web/ and a small JSON API. All data structures run here in Python;
# the browser only shows data and sends actions.
# Run: python3 server.py, then open http://localhost:8000

import json
import os
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import storage
from ds.stack import Stack
from models.patient import SEVERITY_LABELS
from services import reports
from services.routing import HERE, build_default_network, nearest_hospital_with
from services.undo import undo_action

PORT = 8000
WEB_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
# Resource suggested by severity when the user picks "suggested".
SUGGESTED_RESOURCE = {1: "icu", 2: "bed", 3: "bed", 4: "none", 5: "none"}

# Shared state for every request: loaded from MongoDB once when the server starts.
triage, allocator = storage.load()
network, availability = build_default_network()
# Every action pushes a tuple here; Undo pops the latest one (last in, first out).
undo = Stack()


# An error the user should see, e.g. "No patients waiting." Sent back as HTTP 400.
class ApiError(Exception):
    pass


# Patient as a dictionary for the browser, plus the label and waiting time.
def patient_json(p):
    data = p.to_dict()
    data["label"] = p.label()
    data["wait"] = p.wait_time()
    return data


def patients_json(patient_list):
    result = []
    for p in patient_list:
        result.append(patient_json(p))
    return result


def get_patient(pid, needed_status=None):
    p = triage.search(str(pid))
    if p is None:
        raise ApiError("No patient with that ID.")
    if needed_status is not None and p.status != needed_status:
        raise ApiError(f"{p.pid} is '{p.status}'. It must be '{needed_status}'.")
    return p


def check_severity(value):
    severity = int(value)
    if severity < 1 or severity > 5:
        raise ApiError("Severity must be 1 to 5.")
    return severity


def check_resource(value, allow_none=False):
    options = ["bed", "icu", "ventilator"]
    if allow_none:
        options.append("none")
    if value not in options:
        raise ApiError("Resource must be one of: " + ", ".join(options))
    return value


# Everything the page needs to redraw: sorted queue, patients seen, resources and report numbers.
def api_state():
    everyone = list(triage.patients.values())

    seen = []
    for p in everyone:
        if p.status != "waiting":
            seen.append(p)

    counts = {}
    for p in everyone:
        if p.status not in counts:
            counts[p.status] = 0
        counts[p.status] = counts[p.status] + 1

    status = {}
    for rtype in allocator.free:
        status[rtype] = {"free": allocator.available(rtype), "total": allocator.count(rtype)}

    resources = []
    for r in allocator.resources.values():
        resources.append(r.to_dict())

    avg_by_severity = {}
    for severity in SEVERITY_LABELS:
        group = reports.patients_with_severity(everyone, severity)
        avg_by_severity[severity] = reports.avg_wait_time(group)

    longest = reports.merge_sort(reports.treated_patients(everyone), "wait", reverse=True)

    return {
        "queue": patients_json(reports.merge_sort(triage.waiting(), "priority")),
        "seen": patients_json(reports.merge_sort(seen, "arrival", reverse=True)),
        "resources": resources,
        "status": status,
        "counts": counts,
        "total": len(everyone),
        "avg_wait": reports.avg_wait_time(everyone),
        "avg_by_severity": avg_by_severity,
        "longest": patients_json(longest[:5]),
        "can_undo": not undo.is_empty(),
    }


def api_suggest(query):
    symptoms = query.get("symptoms", "")
    severity = triage.assign_severity(symptoms)
    return {"severity": severity, "label": SEVERITY_LABELS[severity]}


def api_patient(query):
    p = get_patient(query.get("pid", ""))
    return {"patient": patient_json(p)}


# Give a free resource from the queue. If none is free, use Dijkstra to suggest
# the nearest hospital that has one (the browser then asks whether to transfer).
def assign_resource(p, rtype):
    rid = allocator.allocate(p, rtype)
    if rid is not None:
        undo.push(("allocate", p.pid, rid))
        return {"message": f"Assigned {rid} to {p.pid}."}
    result = nearest_hospital_with(network, HERE, rtype, availability)
    if result is None:
        return {"message": f"No free {rtype} here or nearby. {p.pid} stays under treatment here."}
    hospital, km, path = result
    transfer = {"pid": p.pid, "name": p.name, "hospital": hospital, "km": km, "path": path, "rtype": rtype}
    return {"message": f"No free {rtype} here. Nearest with one: {hospital} ({km} km).", "transfer": transfer}


# Validate the form, then add the patient to the dictionary and the heap.
def api_register(body):
    name = str(body.get("name", "")).strip()
    if name == "":
        raise ApiError("Name is required.")
    age = int(body.get("age"))
    if age < 0 or age > 120:
        raise ApiError("Age must be 0 to 120.")
    symptoms = str(body.get("symptoms", "")).strip()
    severity = body.get("severity")
    if severity is None or severity == "":
        severity = triage.assign_severity(symptoms)
    else:
        severity = check_severity(severity)
    p = triage.register(name, age, symptoms, severity)
    undo.push(("register", p.pid))
    return {"message": f"Registered {p.pid} ({p.name}) as {severity} - {p.label()}. "
                       f"Queue position {triage.position(p.pid)}."}


# Pop the most urgent patient from the heap, then assign the suggested or chosen resource.
def api_treat(body):
    choice = body.get("resource", "auto")
    if choice != "auto":
        check_resource(choice, allow_none=True)
    p = triage.next_patient()
    if p is None:
        raise ApiError("No patients waiting.")
    undo.push(("treat", p.pid))
    if choice == "auto":
        rtype = SUGGESTED_RESOURCE[p.severity]
    else:
        rtype = choice
    message = f"Now treating {p.pid} ({p.name}, {p.label()})."
    if rtype == "none":
        return {"message": message}
    result = assign_resource(p, rtype)
    result["message"] = message + " " + result["message"]
    return result


# Change a waiting patient's severity; the heap moves them up or down.
def api_update(body):
    p = get_patient(body.get("pid", ""), "waiting")
    severity = check_severity(body.get("severity"))
    if severity == p.severity:
        raise ApiError(f"Severity is already {severity}.")
    old = triage.update_condition(p.pid, severity)
    undo.push(("update", p.pid, old))
    return {"message": f"{p.pid} changed {old} -> {severity}. New queue position {triage.position(p.pid)}."}


def api_allocate(body):
    p = get_patient(body.get("pid", ""), "treating")
    if p.resource is not None:
        raise ApiError(f"{p.pid} already has {p.resource}.")
    rtype = check_resource(body.get("rtype"))
    return assign_resource(p, rtype)


def api_transfer(body):
    p = get_patient(body.get("pid", ""), "treating")
    hospital = str(body.get("hospital", "another hospital"))
    p.status = "transferred"
    p.log("Transferred to " + hospital)
    undo.push(("transfer", p.pid))
    return {"message": f"{p.pid} transferred to {hospital}."}


# Finish treatment and return the patient's resource to the free queue.
def api_discharge(body):
    p = get_patient(body.get("pid", ""), "treating")
    rid = p.resource
    p.status = "discharged"
    p.end_time = time.time()
    undo.push(("discharge", p.pid, rid))
    if rid is None:
        p.log("Discharged")
        return {"message": f"{p.pid} discharged."}
    allocator.release(rid)
    p.resource = None
    p.log("Discharged, released " + rid)
    return {"message": f"{p.pid} discharged. {rid} is free again."}


# Reverse the most recent action (see services/undo.py).
def api_undo(body):
    action = undo.pop()
    if action is None:
        raise ApiError("Nothing to undo.")
    return {"message": undo_action(action, triage, allocator)}


# GET requests only read data.
def run_get_api(path, query):
    if path == "/api/state":
        return api_state()
    if path == "/api/suggest":
        return api_suggest(query)
    if path == "/api/patient":
        return api_patient(query)
    return None


# POST requests change data, so everything is saved to MongoDB afterwards.
def run_post_api(path, body):
    if path == "/api/register":
        result = api_register(body)
    elif path == "/api/treat":
        result = api_treat(body)
    elif path == "/api/update":
        result = api_update(body)
    elif path == "/api/allocate":
        result = api_allocate(body)
    elif path == "/api/transfer":
        result = api_transfer(body)
    elif path == "/api/discharge":
        result = api_discharge(body)
    elif path == "/api/undo":
        result = api_undo(body)
    else:
        return None
    try:
        storage.save(triage, allocator)
    except Exception:
        raise ApiError("Action done, but saving to MongoDB failed. Check internet.")
    return result


# Handles each browser request: page files (HTML, CSS, JS) or /api/... calls.
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/" or url.path == "/index.html":
            self.send_file("index.html", "text/html")
        elif url.path == "/style.css":
            self.send_file("style.css", "text/css")
        elif url.path == "/app.js":
            self.send_file("app.js", "text/javascript")
        else:
            query = {}
            for key, values in parse_qs(url.query).items():
                query[key] = values[0]
            self.handle_api(url.path, query, False)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        text = self.rfile.read(length)
        try:
            body = json.loads(text)
        except ValueError:
            body = {}
        self.handle_api(urlparse(self.path).path, body, True)

    # Run the API function and send its result as JSON, or an error message.
    def handle_api(self, path, data, is_post):
        try:
            if is_post:
                result = run_post_api(path, data)
            else:
                result = run_get_api(path, data)
            if result is None:
                self.send_json(404, {"error": "Not found"})
            else:
                self.send_json(200, result)
        except ApiError as error:
            self.send_json(400, {"error": str(error)})
        except (ValueError, TypeError):
            self.send_json(400, {"error": "Invalid input."})

    def send_file(self, name, content_type):
        with open(os.path.join(WEB_FOLDER, name), "rb") as f:
            self.send(200, f.read(), content_type + "; charset=utf-8")

    def send_json(self, code, data):
        self.send(code, json.dumps(data).encode(), "application/json")

    def send(self, code, body, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"Hospital Emergency Queue running at {url}  (Ctrl+C to stop)")
    print("Data storage: MongoDB Atlas (database hospital_er)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    storage.save(triage, allocator)
    print("\nData saved. Server stopped.")
