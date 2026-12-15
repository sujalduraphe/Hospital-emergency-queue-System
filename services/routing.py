# Nearby hospital network, used when this hospital has no free resource of the needed type.

from ds.graph import Graph, INFINITY

HERE = "Central Hospital"


# Sample road network (distances in km) and free resources at the other hospitals.
# In a real system these counts would come live from each hospital.
def build_default_network():
    g = Graph()
    roads = [
        ("Central Hospital", "Northside Hospital", 6),
        ("Central Hospital", "Eastview Hospital", 4),
        ("Central Hospital", "Lakeside Clinic", 9),
        ("Eastview Hospital", "Northside Hospital", 3),
        ("Eastview Hospital", "Riverside Hospital", 5),
        ("Lakeside Clinic", "Riverside Hospital", 3),
        ("Northside Hospital", "Hilltop Medical", 7),
        ("Riverside Hospital", "Hilltop Medical", 4),
    ]
    for a, b, km in roads:
        g.add_edge(a, b, km)

    availability = {
        "Northside Hospital": {"bed": 4, "icu": 1, "ventilator": 0},
        "Eastview Hospital": {"bed": 2, "icu": 0, "ventilator": 1},
        "Lakeside Clinic": {"bed": 6, "icu": 0, "ventilator": 0},
        "Riverside Hospital": {"bed": 3, "icu": 2, "ventilator": 1},
        "Hilltop Medical": {"bed": 5, "icu": 3, "ventilator": 2},
    }
    return g, availability


# Run Dijkstra once, then pick the closest hospital that has a free resource of this type.
# Returns (hospital, km, route) or None.
def nearest_hospital_with(graph, start, rtype, availability):
    dist, prev = graph.dijkstra(start)
    best = None
    best_km = INFINITY
    for hospital in dist:
        if hospital == start or hospital not in availability:
            continue
        if availability[hospital][rtype] > 0 and dist[hospital] < best_km:
            best = hospital
            best_km = dist[hospital]
    if best is None:
        return None
    return best, best_km, graph.get_path(prev, best)
