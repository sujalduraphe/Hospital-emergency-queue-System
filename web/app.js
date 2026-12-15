// Browser side of the Hospital Emergency Queue.
// All data structures run in Python (server.py). This file only shows the data and
// sends the user's actions to the server as JSON, then redraws the page.

const SEVERITY = { 1: "Critical", 2: "Emergency", 3: "Urgent", 4: "Less urgent", 5: "Minor" };
const RESOURCE_TYPES = ["bed", "icu", "ventilator"];
let pendingTransfer = null;
let toastTimer = null;

function byId(id) {
  return document.getElementById(id);
}

// Call the server: GET when there is no body, POST (JSON) when there is.
async function api(path, body) {
  let options = {};
  if (body !== undefined) {
    options = {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    };
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Something went wrong.");
  }
  return data;
}

// Create an element. Text is set with textContent so a patient name can never run as HTML.
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) {
    node.textContent = text;
  }
  if (className) {
    node.className = className;
  }
  return node;
}

function badge(severity) {
  return el("span", severity + " - " + SEVERITY[severity], "badge sev" + severity);
}

function resourceName(type) {
  if (type === "icu") {
    return "ICU";
  }
  return type.charAt(0).toUpperCase() + type.slice(1);
}

function formatWait(seconds) {
  if (seconds === null || seconds === undefined) {
    return "-";
  }
  const total = Math.round(seconds);
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  if (hours > 0) {
    return hours + "h " + minutes + "m";
  }
  return minutes + "m " + (total % 60) + "s";
}

function show(id, visible) {
  if (visible) {
    byId(id).classList.remove("hidden");
  } else {
    byId(id).classList.add("hidden");
  }
}

function toast(message, isError) {
  const box = byId("toast");
  box.textContent = message;
  box.className = "toast";
  if (isError) {
    box.className = "toast error";
  }
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () {
    box.classList.add("hidden");
  }, 4500);
}

// Send an action, show its message, then redraw everything from the server's state.
async function act(path, body) {
  try {
    const result = await api(path, body);
    toast(result.message);
    if (result.transfer) {
      showTransfer(result.transfer);
    }
    await refresh();
    return result;
  } catch (error) {
    toast(error.message, true);
    return null;
  }
}

function kv(key, value) {
  const line = el("p", null, "kv");
  line.append(el("b", key), document.createTextNode(" " + value));
  return line;
}

function renderStats(s) {
  const box = byId("stats");
  box.innerHTML = "";
  const values = [
    s.queue.length,
    s.counts.treating || 0,
    s.counts.discharged || 0,
    s.status.bed.free + "/" + s.status.bed.total,
    s.status.icu.free + "/" + s.status.icu.total,
    s.status.ventilator.free + "/" + s.status.ventilator.total,
  ];
  const labels = ["Waiting", "Under treatment", "Discharged", "Free beds", "Free ICU", "Free ventilators"];
  for (let i = 0; i < values.length; i++) {
    const card = el("div", null, "stat");
    card.append(el("b", values[i]), el("span", labels[i]));
    box.append(card);
  }
}

function severitySelect(patient) {
  const select = el("select");
  for (let n = 1; n <= 5; n++) {
    const option = el("option", n + " - " + SEVERITY[n]);
    option.value = n;
    if (n === patient.severity) {
      option.selected = true;
    }
    select.append(option);
  }
  select.onchange = function () {
    act("/api/update", { pid: patient.pid, severity: Number(select.value) });
  };
  return select;
}

// The queue arrives already merge-sorted by the server: row 1 is the next patient (top of the heap).
function renderQueue(queue) {
  const body = byId("queueBody");
  body.innerHTML = "";
  show("queueEmpty", queue.length === 0);

  for (let i = 0; i < queue.length; i++) {
    const p = queue[i];
    const row = el("tr");
    if (i === 0) {
      row.className = "top";
    }
    const severityCell = el("td");
    severityCell.append(badge(p.severity));
    const changeCell = el("td");
    changeCell.append(severitySelect(p));
    row.append(el("td", i + 1), el("td", p.pid), el("td", p.name), el("td", p.age),
               severityCell, el("td", p.symptoms || "-"), changeCell);
    body.append(row);
  }
}

function actionButtons(p) {
  const wrap = el("div", null, "inline");
  if (!p.resource) {
    const pick = el("select");
    for (const type of RESOURCE_TYPES) {
      const option = el("option", resourceName(type));
      option.value = type;
      pick.append(option);
    }
    const assign = el("button", "Assign", "small secondary");
    assign.onclick = function () {
      act("/api/allocate", { pid: p.pid, rtype: pick.value });
    };
    wrap.append(pick, assign);
  }
  const discharge = el("button", "Discharge", "small");
  discharge.onclick = function () {
    act("/api/discharge", { pid: p.pid });
  };
  wrap.append(discharge);
  return wrap;
}

function renderSeen(seen) {
  const body = byId("seenBody");
  body.innerHTML = "";
  show("seenEmpty", seen.length === 0);

  for (const p of seen) {
    const row = el("tr");
    const severityCell = el("td");
    severityCell.append(badge(p.severity));
    const actions = el("td");
    if (p.status === "treating") {
      actions.append(actionButtons(p));
    } else {
      actions.textContent = "-";
    }
    row.append(el("td", p.pid), el("td", p.name), severityCell,
               el("td", p.status, "status " + p.status), el("td", p.resource || "-"),
               el("td", formatWait(p.wait)), actions);
    body.append(row);
  }
}

// One block per type: a usage bar and a chip for each bed / ICU / ventilator (red = in use).
function renderResources(s) {
  const box = byId("resources");
  box.innerHTML = "";
  for (const type of RESOURCE_TYPES) {
    const free = s.status[type].free;
    const total = s.status[type].total;

    const top = el("div", null, "res-top");
    top.append(el("span", resourceName(type)), el("span", free + " free / " + total));

    const bar = el("div", null, "bar");
    const fill = el("div");
    let percent = 0;
    if (total > 0) {
      percent = ((total - free) / total) * 100;
    }
    fill.style.width = percent + "%";
    bar.append(fill);

    const chips = el("div", null, "chips");
    for (const r of s.resources) {
      if (r.rtype !== type) {
        continue;
      }
      if (r.occupied_by) {
        chips.append(el("span", r.rid + ": " + r.occupied_by, "chip used"));
      } else {
        chips.append(el("span", r.rid, "chip"));
      }
    }

    const block = el("div", null, "res");
    block.append(top, bar, chips);
    box.append(block);
  }
}

function renderReports(s) {
  const box = byId("reports");
  box.innerHTML = "";
  box.append(kv("Registered", s.total));
  box.append(kv("Transferred", s.counts.transferred || 0));
  box.append(kv("Avg wait", formatWait(s.avg_wait)));

  box.append(el("h3", "Average wait by severity", "kv"));
  for (let n = 1; n <= 5; n++) {
    box.append(kv(n + " - " + SEVERITY[n], formatWait(s.avg_by_severity[n])));
  }

  if (s.longest.length > 0) {
    box.append(el("h3", "Longest waits", "kv"));
    for (const p of s.longest) {
      box.append(kv(p.pid, p.name + " - " + formatWait(p.wait)));
    }
  }
}

// Ask the server for the full current state and redraw every panel.
async function refresh() {
  const s = await api("/api/state");
  renderStats(s);
  renderQueue(s.queue);
  renderSeen(s.seen);
  renderResources(s);
  renderReports(s);
  byId("undoBtn").disabled = !s.can_undo;
}

// Shown when nothing is free here: the server's Dijkstra result with distance and route.
function showTransfer(t) {
  pendingTransfer = t;
  byId("transferText").textContent =
    t.pid + " (" + t.name + ") needs a " + t.rtype.toUpperCase() + ". Nearest with one free: " +
    t.hospital + ", " + t.km + " km. Route: " + t.path.join(" -> ");
  show("transferBox", true);
}

byId("transferYes").onclick = async function () {
  show("transferBox", false);
  if (pendingTransfer) {
    await act("/api/transfer", { pid: pendingTransfer.pid, hospital: pendingTransfer.hospital });
  }
  pendingTransfer = null;
};

byId("transferNo").onclick = function () {
  show("transferBox", false);
  pendingTransfer = null;
};

byId("registerForm").onsubmit = async function (event) {
  event.preventDefault();
  const form = event.target;
  const result = await act("/api/register", {
    name: form.name.value,
    age: Number(form.age.value),
    symptoms: form.symptoms.value,
    severity: form.severity.value,
  });
  if (result) {
    form.reset();
    byId("suggestHint").textContent = "";
  }
};

// When the symptoms box changes, ask the server which severity the keywords suggest.
byId("symptoms").onchange = async function () {
  const text = byId("symptoms").value.trim();
  byId("suggestHint").textContent = "";
  if (text === "") {
    return;
  }
  const r = await api("/api/suggest?symptoms=" + encodeURIComponent(text));
  byId("suggestHint").textContent = "Suggested severity: " + r.severity + " - " + r.label;
};

// Undo pops the latest action from the server's stack.
byId("undoBtn").onclick = function () {
  act("/api/undo", {});
};

byId("treatBtn").onclick = function () {
  act("/api/treat", { resource: byId("treatResource").value });
};

byId("searchForm").onsubmit = async function (event) {
  event.preventDefault();
  const box = byId("searchResult");
  box.innerHTML = "";
  try {
    const pid = byId("searchPid").value.trim();
    const data = await api("/api/patient?pid=" + encodeURIComponent(pid));
    const p = data.patient;

    const out = el("div", null, "result");
    const severityLine = el("p", null, "kv");
    severityLine.append(el("b", "Severity"), document.createTextNode(" "), badge(p.severity));
    out.append(kv("Name", p.name + " (" + p.age + ")"));
    out.append(kv("Symptoms", p.symptoms || "-"));
    out.append(severityLine);
    out.append(kv("Status", p.status));
    out.append(kv("Resource", p.resource || "-"));
    out.append(kv("Waited", formatWait(p.wait)));

    out.append(el("h3", "History (linked list)", "kv"));
    const list = el("ol");
    for (const entry of p.history) {
      list.append(el("li", entry));
    }
    out.append(list);
    box.append(out);
  } catch (error) {
    box.append(el("p", error.message, "empty"));
  }
};

refresh().catch(function () {
  toast("Can't reach the server. Is server.py running?", true);
});
