# Sorting and statistics for the queue table and the reports panel.

# What merge_sort compares: "priority" for the queue, "arrival" for patients seen, "wait" for longest waits.
def sort_value(item, by):
    if by == "priority":
        return (item.severity, item.arrival_no)
    if by == "arrival":
        return item.arrival_no
    if by == "wait":
        return item.wait_time()
    return item


# Merge sort: split in half until single items, then merge the sorted halves. O(n log n)
# The heap only keeps its top in order, so a copy is sorted to show the full queue.
def merge_sort(items, by=None, reverse=False):
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], by, reverse)
    right = merge_sort(items[mid:], by, reverse)

    # Merge: repeatedly take the smaller front item of the two sorted halves.
    merged = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        a = sort_value(left[i], by)
        b = sort_value(right[j], by)
        if reverse:
            take_left = a >= b
        else:
            # "<=" keeps the sort stable: equal items keep their arrival order.
            take_left = a <= b
        if take_left:
            merged.append(left[i])
            i = i + 1
        else:
            merged.append(right[j])
            j = j + 1
    # One half is used up; copy whatever is left in the other half.
    while i < len(left):
        merged.append(left[i])
        i = i + 1
    while j < len(right):
        merged.append(right[j])
        j = j + 1
    return merged


def treated_patients(patients):
    result = []
    for p in patients:
        if p.wait_time() is not None:
            result.append(p)
    return result


# Average waiting time (seconds) of patients whose treatment has started.
def avg_wait_time(patients):
    treated = treated_patients(patients)
    if len(treated) == 0:
        return 0
    total = 0
    for p in treated:
        total = total + p.wait_time()
    return total / len(treated)


def patients_with_severity(patients, severity):
    result = []
    for p in patients:
        if p.severity == severity:
            result.append(p)
    return result
