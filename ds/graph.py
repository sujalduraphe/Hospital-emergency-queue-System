# Weighted, undirected graph of hospitals (nodes) and roads (edges, weight = km),
# stored as an adjacency list, with Dijkstra's shortest-path algorithm.

from ds.heap import MinHeap

INFINITY = float("inf")


class Graph:
    def __init__(self):
        # {hospital: [(neighbour, km), ...]}
        self.adj = {}

    # Roads go both ways, so the edge is stored in both directions.
    def add_edge(self, a, b, km):
        if a not in self.adj:
            self.adj[a] = []
        if b not in self.adj:
            self.adj[b] = []
        self.adj[a].append((b, km))
        self.adj[b].append((a, km))

    # Shortest distance from start to every hospital. O((V + E) log V)
    # Returns dist (hospital -> km) and prev (hospital -> previous hospital on the shortest route).
    def dijkstra(self, start):
        dist = {}
        prev = {}
        for place in self.adj:
            dist[place] = INFINITY
            prev[place] = None
        dist[start] = 0

        # The same MinHeap as the patient queue: (distance, hospital) tuples,
        # so the closest unfinished hospital always comes out first.
        heap = MinHeap()
        heap.push((0, start))
        while not heap.is_empty():
            d, place = heap.pop()
            # A shorter route to this hospital was already found, so this heap entry is outdated.
            if d > dist[place]:
                continue
            for neighbour, km in self.adj[place]:
                new_d = d + km
                # Going through this hospital is shorter: update the distance and remember the route.
                if new_d < dist[neighbour]:
                    dist[neighbour] = new_d
                    prev[neighbour] = place
                    heap.push((new_d, neighbour))
        return dist, prev

    # Walk backwards through prev from the target to the start, building the route.
    def get_path(self, prev, target):
        path = []
        while target is not None:
            path.insert(0, target)
            target = prev[target]
        return path
