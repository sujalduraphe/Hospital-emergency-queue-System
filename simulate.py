# Simulation: the same random patients are treated by one doctor twice, once with a normal
# FIFO queue and once with the MinHeap, to compare average waiting time per severity.
# The fixed SEED makes every run produce the same patients and results.

import random
from collections import deque

from ds.heap import MinHeap
from models.patient import SEVERITY_LABELS

NUM_PATIENTS = 300
SEED = 42


# Each patient is a tuple (severity, arrival number, arrival minute, treatment minutes).
# The tuple order means the heap compares severity first, then arrival number, like real patients.
def generate_patients():
    random.seed(SEED)
    patients = []
    clock = 0.0
    for i in range(NUM_PATIENTS):
        # A new patient every 4 minutes on average.
        clock = clock + random.expovariate(1 / 4)
        # Few critical cases, many urgent and minor ones.
        severity = random.choices([1, 2, 3, 4, 5], weights=[5, 15, 30, 30, 20])[0]
        treatment_time = random.uniform(3, 5)
        patients.append((severity, i, clock, treatment_time))
    return patients


# Returns {severity: [waiting minutes of each patient]} for one queue type.
def run(patients, use_heap):
    if use_heap:
        queue = MinHeap()
    else:
        queue = deque()
    waits = {}
    for severity in SEVERITY_LABELS:
        waits[severity] = []

    clock = 0.0
    next_arrival = 0
    served = 0
    while served < len(patients):
        # Everyone who has arrived by now joins the queue.
        while next_arrival < len(patients) and patients[next_arrival][2] <= clock:
            if use_heap:
                queue.push(patients[next_arrival])
            else:
                queue.append(patients[next_arrival])
            next_arrival = next_arrival + 1

        if use_heap:
            empty = queue.is_empty()
        else:
            empty = len(queue) == 0
        # Nobody waiting: the doctor is idle until the next patient arrives.
        if empty:
            clock = patients[next_arrival][2]
            continue

        # Heap gives the most urgent patient; FIFO gives whoever came first.
        if use_heap:
            patient = queue.pop()
        else:
            patient = queue.popleft()
        severity = patient[0]
        arrival = patient[2]
        treatment_time = patient[3]
        waits[severity].append(clock - arrival)
        clock = clock + treatment_time
        served = served + 1
    return waits


def average(values):
    if len(values) == 0:
        return 0
    return sum(values) / len(values)


def save_chart(heap_waits, fifo_waits):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping chart (pip install matplotlib).")
        return

    labels = []
    fifo = []
    heap = []
    for severity in SEVERITY_LABELS:
        labels.append(f"{severity}-{SEVERITY_LABELS[severity]}")
        fifo.append(average(fifo_waits[severity]))
        heap.append(average(heap_waits[severity]))

    left = []
    right = []
    for x in range(len(labels)):
        left.append(x - 0.2)
        right.append(x + 0.2)
    plt.figure(figsize=(8, 4.5))
    plt.bar(left, fifo, width=0.4, label="FIFO queue")
    plt.bar(right, heap, width=0.4, label="Priority queue (MinHeap)")
    plt.xticks(range(len(labels)), labels)
    plt.ylabel("Average wait (minutes)")
    plt.title("Emergency wait time by severity")
    plt.legend()
    plt.tight_layout()
    plt.savefig("simulation_results.png", dpi=150)
    print("Chart saved to simulation_results.png")


def main():
    patients = generate_patients()
    heap_waits = run(patients, True)
    fifo_waits = run(patients, False)

    print(f"\nSimulated {NUM_PATIENTS} patients, 1 doctor")
    print("Severity          Count   FIFO wait     Priority wait")
    for severity in SEVERITY_LABELS:
        label = f"{severity}-{SEVERITY_LABELS[severity]}"
        count = len(heap_waits[severity])
        fifo = average(fifo_waits[severity])
        heap = average(heap_waits[severity])
        print(f"{label:<18}{count:<8}{fifo:<14.1f}{heap:<14.1f}")
    print("(minutes)")

    critical_fifo = average(fifo_waits[1])
    critical_heap = average(heap_waits[1])
    if critical_heap > 0:
        print(f"\nCritical patients wait {critical_fifo / critical_heap:.1f}x longer with FIFO.")

    save_chart(heap_waits, fifo_waits)


if __name__ == "__main__":
    main()
