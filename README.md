# Hospital Emergency Queue & Resource System

Data Structures using Python - MCA project.

A hospital emergency system that treats the most critical patient first (not first come, first served), assigns beds / ICU / ventilators, and finds the nearest other hospital when nothing is free. It runs as a website and stores all data in MongoDB Atlas.

## SDG goals

| SDG | How the project supports it |
|---|---|
| SDG 3 - Good Health and Well-being | Critical patients are treated first (about 9x faster than first come, first served, see simulation) |
| SDG 9 - Industry, Innovation and Infrastructure | Better use of limited beds, ICU and ventilators, and routing to nearby hospitals |
| SDG 10 - Reduced Inequalities | Priority depends only on how sick the patient is |

## How to run

Needs Python 3.8 or newer, `pymongo` (`python3 -m pip install pymongo`) and an internet connection. Open a terminal inside the project folder:

```
python3 server.py                    # website, opens http://localhost:8000
python3 simulate.py                  # heap vs normal queue comparison
python3 -m unittest discover tests   # tests
```

Stop the website with Ctrl+C. On Windows use `python` instead of `python3`.

## Data structures used

| Data structure | File | Used for | Speed |
|---|---|---|---|
| Min-heap (priority queue) | `ds/heap.py` | Waiting queue, most critical patient on top | push / pop O(log n) |
| Dictionary (hash map) | `services/triage.py` | Find a patient by ID | O(1) |
| Queue (`deque`) | `services/allocator.py` | Free beds / ICU / ventilators | O(1) |
| Linked list | `ds/linked_list.py` | Each patient's treatment history | append O(1) |
| Stack | `ds/stack.py` | Undo last action (LIFO) | O(1) |
| Graph + Dijkstra | `ds/graph.py` | Nearest hospital with a free resource | O((V + E) log V) |
| Merge sort | `services/reports.py` | Sorted queue and reports | O(n log n) |

The heap, linked list, stack, graph, Dijkstra and merge sort are written by hand.

## Features

1. Register patient (severity suggested from symptoms, can be changed)
2. Treat next patient (most critical first, earlier arrival breaks ties)
3. Update condition (patient moves up or down the queue)
4. Allocate bed / ICU / ventilator
5. Discharge (frees the resource)
6. Search patient by ID with full history
7. View waiting queue
8. View resources
9. Reports
10. Undo last action (stack)

When no resource is free, "Treat next patient" uses Dijkstra to offer a transfer to the nearest hospital.

## Data storage

All data is saved in **MongoDB Atlas** (database `hospital_er`).

Before running, create a file called `mongo_uri.txt` in the project folder with your Atlas connection string on one line, for example:

```
mongodb+srv://<username>:<password>@<cluster>.mongodb.net/
```

This file contains a password, so it is listed in `.gitignore` and never uploaded. If the file is missing or the connection fails, the server stops with an error.

MongoDB collections: `patients` (one document per patient), `resources` (one per bed / ICU / ventilator), `meta` (the ID counter).

## Project structure

```
server.py        website server (Python standard library only)
storage.py       saves to MongoDB
simulate.py      heap vs normal queue simulation (chart needs: pip install matplotlib)
ds/              heap, linked list, stack, graph
models/          Patient, Resource
services/        triage, allocator, routing, reports, undo
web/             index.html, style.css, app.js
tests/           unit tests
```

## Severity levels

| Level | Label | Example symptoms | Suggested resource |
|---|---|---|---|
| 1 | Critical | chest pain, stroke, unconscious | ICU |
| 2 | Emergency | breathing difficulty, head injury, burn | Bed |
| 3 | Urgent | fracture, high fever, vomiting | Bed |
| 4 | Less urgent | fever, sprain, cut | None |
| 5 | Minor | cough, cold, headache | None |

## Simulation result (300 patients, 1 doctor)

| Severity | Normal queue wait (min) | Priority queue wait (min) |
|---|---|---|
| 1 Critical | 15.4 | 1.6 |
| 2 Emergency | 20.3 | 2.0 |
| 3 Urgent | 22.7 | 4.3 |
| 4 Less urgent | 19.6 | 15.1 |
| 5 Minor | 20.9 | 72.6 |

Minor cases wait longer. That is the intended trade-off of triage.
