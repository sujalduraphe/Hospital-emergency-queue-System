# Reverses one action popped from the undo stack.
# Each action is a tuple that stores just enough to reverse it, e.g. ("allocate", "P0002", "ICU-01").

def undo_action(action, triage, allocator):
    kind = action[0]
    pid = action[1]
    p = triage.search(pid)

    if kind == "register":
        triage.unregister(pid)
        return "Undone: registration of " + pid

    if kind == "treat":
        triage.requeue(p)
        return "Undone: " + pid + " is back in the queue"

    if kind == "update":
        old = action[2]
        p.severity = old
        triage.queue.update(p)
        p.log(f"Undo: severity restored to {old}")
        return f"Undone: {pid} severity restored to {old}"

    if kind == "allocate":
        rid = action[2]
        allocator.release(rid)
        p.resource = None
        p.log("Undo: released " + rid)
        return "Undone: " + rid + " released from " + pid

    if kind == "transfer":
        p.status = "treating"
        p.log("Undo: transfer cancelled")
        return "Undone: transfer of " + pid

    if kind == "discharge":
        rid = action[2]
        p.status = "treating"
        p.end_time = None
        p.log("Undo: discharge cancelled")
        if rid is not None:
            allocator.allocate_specific(p, rid)
        return "Undone: discharge of " + pid

    return "Nothing to undo"
