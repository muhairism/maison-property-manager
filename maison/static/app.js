"use strict";
const $ = (q, root = document) => root.querySelector(q);
const state = {
  data: null,
  view: "overview",
  query: "",
  tab: "overdue",
  filter: "all",
  form: null,
  team: "all",
};
const escapeHTML = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const moneyLabel = (minor) =>
  new Intl.NumberFormat("en-AE", {
    style: "currency",
    currency: "AED",
    maximumFractionDigits: minor % 100 ? 2 : 0,
  }).format(minor / 100);
const dateLabel = (value) =>
  new Date(value + "T12:00:00").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const initials = (name) =>
  name
    .split(" ")
    .map((x) => x[0])
    .slice(0, 2)
    .join("");
const paths = {
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  properties:
    "M4 21V5l8-3v19 M12 8h8v13 M2 21h20 M7 7h1 M7 11h1 M7 15h1 M16 12h1 M16 16h1",
  tenants:
    "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M16 3a4 4 0 0 1 0 8 M22 21v-2a4 4 0 0 0-3-3.87 M9 3a4 4 0 1 0 0 8a4 4 0 0 0 0-8",
  rent: "M3 5h18v14H3z M3 9h18 M7 14h3 M16 14h1",
  maintenance: "M14 6a5 5 0 0 0-6 6L2 18l4 4 6-6a5 5 0 0 0 6-6l-3 3-4-4 3-3",
  activity: "M3 12h4l3-7 4 14 3-7h4",
  plus: "M12 5v14 M5 12h14",
  download: "M12 3v12 M7 10l5 5 5-5 M4 17v4h16v-4",
  check: "M5 12l4 4L19 6",
  calendar: "M4 5h16v16H4z M8 3v4 M16 3v4 M4 10h16",
  arrow: "M9 5l7 7-7 7",
};
const icon = (name) =>
  `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name] || paths.properties}"></path></svg>`;
const button = (label, action, id = "", primary = false) =>
  `<button type="button" class="button ${primary ? "primary" : "secondary"}" data-action="${action}" data-id="${id}">${primary ? icon("plus") : ""}${label}</button>`;
const smallButton = (label, action, id = "") =>
  `<button type="button" class="button secondary small" data-action="${action}" data-id="${id}">${label}</button>`;
const badge = (value) =>
  `<span class="status ${escapeHTML(value)}">${escapeHTML(value.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase()))}</span>`;
const person = (name) =>
  `<div class="person"><span class="avatar">${escapeHTML(initials(name))}</span><strong>${escapeHTML(name)}</strong></div>`;
const empty = (text) => `<div class="empty">${text}</div>`;
const table = (heads, body) =>
  body.length
    ? `<div class="table-wrap"><table><thead><tr>${heads.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${body.join("")}</tbody></table></div>`
    : empty("No records match this view.");
const matches = (item) =>
  !state.query ||
  Object.values(item).some((value) =>
    String(value).toLowerCase().includes(state.query),
  );
const categoryLabel = (value) =>
  ({
    payment: "Payment issue",
    air_conditioning: "Air conditioning",
    heating: "Heating",
    plumbing: "Plumbing",
    electrical: "Electrical",
    general: "General service",
  })[value] || value;
const currentLease = (unit) =>
  state.data.leases.find(
    (l) =>
      l.unit_id === unit &&
      l.start_date <= state.data.as_of &&
      l.end_date >= state.data.as_of,
  );
const building = `<div class="building-art" aria-hidden="true"><svg viewBox="0 0 180 130"><path d="M26 128V41l39-19 39 19v87M104 128V60h48v68" fill="currentColor" opacity=".35"/><path d="M17 128h145M26 128V41l39-19 39 19v87M104 128V60h48v68M38 52h15v17H38zM75 52h15v17H75zM38 82h15v17H38zM75 82h15v17H75zM56 128v-23h19v23M116 73h12v14h-12zM136 73h8v14h-8zM116 100h12v14h-12zM136 100h8v14h-8z" fill="none" stroke="currentColor" stroke-width="2"/></svg></div>`;

async function load() {
  try {
    const response = await fetch("/api/snapshot");
    if (!response.ok) throw new Error("The workspace could not be loaded.");
    state.data = await response.json();
    $(".local-label").innerHTML =
      state.data.mode === "cloud_demo"
        ? "<span></span>Your cloud demo"
        : "<span></span>Local workspace";
    $("#demo-notice").hidden = state.data.mode !== "cloud_demo";
    render();
  } catch (error) {
    $("#content").innerHTML =
      `<div class="empty"><h1>Unable to load the workspace</h1><p>${escapeHTML(error.message)}</p>${button("Try again", "reload")}</div>`;
  }
}
function navigate(view) {
  if (
    ![
      "overview",
      "properties",
      "tenants",
      "rent",
      "maintenance",
      "assistant",
      "activity",
    ].includes(view)
  )
    view = "overview";
  state.view = view;
  state.query = "";
  state.filter = "all";
  $("#search").value = "";
  location.hash = view;
  render();
}
function heading(kicker, title, description, actions = "") {
  return `<div class="page-head"><div><div class="eyebrow">${kicker}</div><h1>${title}</h1><p>${description}</p></div><div class="actions">${actions}</div></div>`;
}
function metrics() {
  const m = state.data.metrics;
  const cards = [
    [
      "Portfolio occupancy",
      `${m.occupancy_pct}%`,
      `<strong>${m.occupied} occupied</strong> of ${m.units} units`,
      "properties",
      "",
    ],
    [
      "Rent collected",
      moneyLabel(m.collected_minor),
      `<strong>${m.collection_pct}% collected</strong> this month`,
      "rent",
      "",
    ],
    [
      "Outstanding rent",
      moneyLabel(m.overdue_minor),
      "Due before the reporting date",
      "calendar",
      "warn",
    ],
    [
      "Open requests",
      m.open_tickets,
      `<strong>${state.data.tickets.filter((t) => t.priority === "urgent" && t.status !== "resolved").length} urgent</strong> awaiting completion`,
      "maintenance",
      "warn",
    ],
  ];
  return `<div class="metrics">${cards.map(([label, value, note, name, cls]) => `<article class="metric"><div class="metric-top">${label}<span class="metric-icon">${icon(name)}</span></div><div class="value">${value}</div><div class="note ${cls}">${note}</div></article>`).join("")}</div>`;
}
function activityList(limit = 5) {
  return (
    state.data.events
      .filter(matches)
      .slice(0, limit)
      .map(
        (e) =>
          `<div class="activity-item"><span class="activity-mark">${icon(e.entity === "payment" ? "rent" : e.entity === "ticket" ? "maintenance" : "activity")}</span><div><p>${escapeHTML(e.detail)}</p><small>${escapeHTML(e.entity)} · ${dateLabel(e.occurred_at.slice(0, 10))}</small></div></div>`,
      )
      .join("") || empty("Activity appears here as records change.")
  );
}
function propertyCard(p, full = false) {
  const units = state.data.units.filter((u) => u.property_id === p.id);
  const occupied = units.filter((u) => currentLease(u.id)).length;
  return `<article class="property-mini ${full ? "property-card" : ""}">${building}<div class="property-mini-body"><h3>${escapeHTML(p.name)}</h3><p>${escapeHTML(full ? p.address + ", " + p.city : p.city)}</p><div class="unit-count"><span>${occupied} / ${units.length} units occupied</span><strong>${units.length ? Math.round((occupied / units.length) * 100) : 0}%</strong></div>${full ? `<div class="actions">${smallButton("Add unit", "unit", p.id)}${smallButton("View units", "property-filter", p.id)}</div>` : ""}</div></article>`;
}
function overview() {
  const d = state.data,
    m = d.metrics,
    overdue = d.invoices.filter((i) => i.state === "overdue");
  const expiring = d.leases.filter(
    (l) =>
      l.end_date >= d.as_of &&
      (new Date(l.end_date) - new Date(d.as_of)) / 86400000 <= 60,
  );
  const open = d.tickets.filter((t) => t.status !== "resolved");
  const tabs = [
    ["overdue", "Overdue rent", overdue.length],
    ["requests", "Requests & issues", open.length],
    ["leases", "Expiring leases", expiring.length],
  ];
  let attention;
  if (state.tab === "overdue")
    attention = table(
      ["Tenant", "Property / unit", "Balance", "Action"],
      overdue
        .filter(matches)
        .map(
          (i) =>
            `<tr><td>${person(i.tenant_name)}</td><td>${escapeHTML(i.property_name)}<small>Unit ${escapeHTML(i.unit_label)}</small></td><td class="num"><strong>${moneyLabel(i.balance_minor)}</strong><small>Due ${dateLabel(i.due_date)}</small></td><td>${smallButton("Record payment", "payment", i.id)}</td></tr>`,
        ),
    );
  else if (state.tab === "requests")
    attention = table(
      ["Request", "Tenant", "Priority", "Status"],
      open
        .filter(matches)
        .map(
          (t) =>
            `<tr><td><button class="text-button ticket-title" data-action="ticket-detail" data-id="${t.id}">${escapeHTML(t.title)}</button></td><td>${escapeHTML(t.tenant_name || "Unit service")}</td><td>${badge(t.priority)}</td><td>${badge(t.status)}</td></tr>`,
        ),
    );
  else
    attention = table(
      ["Tenant", "Property / unit", "Lease ends", "Action"],
      expiring
        .filter(matches)
        .map(
          (l) =>
            `<tr><td>${person(l.tenant_name)}</td><td>${escapeHTML(l.property_name)}<small>Unit ${escapeHTML(l.unit_label)}</small></td><td>${dateLabel(l.end_date)}</td><td>${smallButton("View tenant", "tenant-detail", l.tenant_id)}</td></tr>`,
        ),
    );
  const collection = d.properties
    .map((p) => {
      const ids = d.leases
        .filter(
          (l) => d.units.find((u) => u.id === l.unit_id)?.property_id === p.id,
        )
        .map((l) => l.id);
      const inv = d.invoices.filter(
        (i) => ids.includes(i.lease_id) && i.period === d.as_of.slice(0, 7),
      );
      const total = inv.reduce((s, i) => s + i.amount_minor, 0),
        paid = inv.reduce((s, i) => s + i.paid_minor, 0);
      return `<div class="collection-row"><div class="collection-label">${escapeHTML(p.name)}<span>${moneyLabel(paid)} / ${moneyLabel(total)}</span></div><progress value="${paid}" max="${total || 1}" aria-label="${escapeHTML(p.name)} rent collected"></progress></div>`;
    })
    .join("");
  return (
    heading(
      "PORTFOLIO OVERVIEW",
      "Your UAE portfolio at a glance.",
      `Your rent, residents and requests, together. Reporting date: ${dateLabel(d.as_of)}.`,
      button("Export ledger", "export") +
        button("New request", "ticket", "", true),
    ) +
    metrics() +
    `<div class="dashboard-grid"><section class="panel"><div class="panel-heading"><div><h2>Needs your attention</h2><p>The next actions across your portfolio.</p></div><span class="tag">${overdue.length + open.length + expiring.length} items</span></div><div class="tabs">${tabs.map(([id, label, n]) => `<button class="tab ${state.tab === id ? "active" : ""}" data-tab="${id}" aria-pressed="${state.tab === id}">${label}<span>${n}</span></button>`).join("")}</div>${attention}<div class="panel-bottom"><span>Balances include partial payments</span><span>${dateLabel(d.as_of)}</span></div></section>
 <section class="panel"><div class="panel-heading"><div><h2>${new Date(d.as_of + "T12:00:00").toLocaleDateString("en-GB", { month: "long" })} rent collection</h2><p>Recorded payments against this month's charges.</p></div>${icon("rent")}</div><div class="collection-total"><strong>${moneyLabel(m.collected_minor)}</strong><span>of ${moneyLabel(m.rent_due_minor)}</span></div><div class="collection-list">${collection}</div><div class="mini-callout">${m.collection_pct}% collected across the portfolio. Payments update the ledger and outstanding balances immediately.</div></section></div>
 <div class="lower-grid"><section class="panel"><div class="panel-heading"><h2>Your properties</h2><button class="text-button" data-view="properties">View portfolio</button></div><div class="property-strip">${d.properties
   .filter(matches)
   .slice(0, 3)
   .map((p) => propertyCard(p))
   .join(
     "",
   )}</div></section><section class="panel"><div class="panel-heading"><h2>Recent activity</h2><button class="text-button" data-view="activity">View all</button></div><div class="activity-list">${activityList(4)}</div></section></div>`
  );
}
function properties() {
  const d = state.data;
  let units = d.units
    .filter(matches)
    .filter(
      (u) => state.filter === "all" || u.property_id === Number(state.filter),
    );
  return (
    heading(
      "PROPERTY DIRECTORY",
      "Spaces, managed simply.",
      "Keep buildings and units together, with occupancy derived from lease dates.",
      button("Add property", "property", "", true),
    ) +
    `<div class="properties-grid">${d.properties
      .filter(matches)
      .map((p) => propertyCard(p, true))
      .join(
        "",
      )}</div><section class="panel"><div class="toolbar"><h2>All units</h2><label> <select id="view-filter" aria-label="Filter property"><option value="all">All properties</option>${d.properties.map((p) => `<option value="${p.id}" ${String(p.id) === state.filter ? "selected" : ""}>${escapeHTML(p.name)}</option>`).join("")}</select></label></div>${table(
      [
        "Property / unit",
        "Bedrooms",
        "Monthly rent",
        "Tenant",
        "Occupancy",
        "Action",
      ],
      units.map((u) => {
        const l = currentLease(u.id);
        return `<tr><td><strong>${escapeHTML(u.property_name)}</strong><small>Unit ${escapeHTML(u.label)}</small></td><td>${u.bedrooms || "Studio"}</td><td>${moneyLabel(u.rent_minor)}</td><td>${l ? escapeHTML(l.tenant_name) : "Available"}</td><td>${badge(l ? "occupied" : "vacant")}</td><td>${l ? smallButton("View tenant", "tenant-detail", l.tenant_id) : smallButton("Create lease", "lease", u.id)} ${smallButton("Report issue", "ticket", u.id)} ${smallButton("Ask AI", "unit-ai", u.id)}</td></tr>`;
      }),
    )}</section>`
  );
}
function tenants() {
  const d = state.data;
  return (
    heading(
      "TENANTS & LEASES",
      "A home for every resident.",
      "Resident details, lease terms and outstanding balances in one place.",
      button("New lease", "lease") + button("Add tenant", "tenant", "", true),
    ) +
    `<section class="panel"><div class="panel-heading"><h2>Tenant directory</h2><span class="tag">${d.tenants.length} residents</span></div>${table(
      ["Tenant", "Email", "Property / unit", "Lease ends", "Balance", "Action"],
      d.tenants.filter(matches).map((t) => {
        const leases = d.leases.filter((l) => l.tenant_id === t.id);
        const active = leases.find(
          (l) => l.start_date <= d.as_of && l.end_date >= d.as_of,
        );
        const balance = d.invoices
          .filter((i) => leases.some((l) => l.id === i.lease_id))
          .reduce((s, i) => s + i.balance_minor, 0);
        return `<tr><td>${person(t.name)}</td><td>${escapeHTML(t.email)}</td><td>${active ? escapeHTML(active.property_name) + `<small>Unit ${escapeHTML(active.unit_label)}</small>` : "No current lease"}</td><td>${active ? dateLabel(active.end_date) : "—"}</td><td class="num">${moneyLabel(balance)}</td><td>${smallButton("View details", "tenant-detail", t.id)} ${!active ? smallButton("Create lease", "tenant-lease", t.id) : ""}</td></tr>`;
      }),
    )}</section>`
  );
}
function rent() {
  const d = state.data;
  const invoices = d.invoices
    .filter(matches)
    .filter((i) => state.filter === "all" || i.state === state.filter);
  return (
    heading(
      "RENT & PAYMENTS",
      "Every payment accounted for.",
      "Record full or partial payments. Unique references prevent duplicate entries.",
      button("Export CSV", "export") +
        button("Create rent charge", "invoice") +
        button("Record payment", "payment", "", true),
    ) +
    `<section class="panel"><div class="toolbar"><h2>Rent ledger</h2><select id="view-filter" aria-label="Filter payment status">${["all", "overdue", "pending", "paid"].map((s) => `<option value="${s}" ${s === state.filter ? "selected" : ""}>${s === "all" ? "All charges" : s[0].toUpperCase() + s.slice(1)}</option>`).join("")}</select></div>${table(
      [
        "Tenant / unit",
        "Period",
        "Due date",
        "Charged",
        "Paid",
        "Balance",
        "Status",
        "Action",
      ],
      invoices.map(
        (i) =>
          `<tr><td><strong>${escapeHTML(i.tenant_name)}</strong><small>${escapeHTML(i.property_name)} · ${escapeHTML(i.unit_label)}</small></td><td>${i.period}</td><td>${dateLabel(i.due_date)}</td><td>${moneyLabel(i.amount_minor)}</td><td>${moneyLabel(i.paid_minor)}</td><td><strong>${moneyLabel(i.balance_minor)}</strong></td><td>${badge(i.state)}</td><td>${i.balance_minor ? smallButton("Record", "payment", i.id) : icon("check")}</td></tr>`,
      ),
    )}<div class="panel-bottom"><span>Amounts stored in integer fils · No late fees or prorating applied</span><span>${invoices.length} charges</span></div></section>`
  );
}
function maintenance() {
  const d = state.data;
  const tickets = d.tickets
    .filter(matches)
    .filter((t) => state.filter === "all" || t.status === state.filter)
    .filter(
      (t) =>
        state.team === "all" ||
        (t.category === "payment" ? "Accounts" : "Maintenance") === state.team,
    );
  return (
    heading(
      "SERVICE & PAYMENT DESK",
      "From reported to resolved.",
      "Report a service problem or payment issue. Track the team, progress and resolution.",
      button("New request", "ticket", "", true),
    ) +
    `<section class="panel"><div class="toolbar"><h2>Request queue</h2><select id="team-filter" aria-label="Filter team">${["all", "Accounts", "Maintenance"].map((t) => `<option value="${t}" ${state.team === t ? "selected" : ""}>${t === "all" ? "All teams" : t}</option>`).join("")}</select><select id="view-filter" aria-label="Filter request status">${["all", "open", "in_progress", "resolved"].map((s) => `<option value="${s}" ${s === state.filter ? "selected" : ""}>${s === "all" ? "All requests" : s.replace("_", " ")}</option>`).join("")}</select></div>${table(
      [
        "Request",
        "Resident / unit",
        "Team",
        "Priority",
        "Status",
        "Updated",
        "Next action",
      ],
      tickets.map(
        (t) =>
          `<tr><td class="ticket-title"><button class="text-button ticket-title" data-action="ticket-detail" data-id="${t.id}">${escapeHTML(t.title)}</button><small>#${String(t.id).padStart(3, "0")} · ${escapeHTML(categoryLabel(t.category))}</small></td><td>${escapeHTML(t.tenant_name || "Unit service")}<small>${escapeHTML(t.property_name)} · ${escapeHTML(t.unit_label)}</small></td><td>${t.category === "payment" ? "Accounts" : "Maintenance"}</td><td>${badge(t.priority)}</td><td>${badge(t.status)}</td><td>${dateLabel(t.updated_date)}</td><td>${smallButton(t.status === "open" ? "Start work" : t.status === "in_progress" ? "Resolve" : "Reopen", t.status === "in_progress" ? "resolve" : "ticket-status", t.id)}</td></tr>`,
      ),
    )}</section>`
  );
}
function activity() {
  return (
    heading(
      "WORKSPACE HISTORY",
      "A record of the work.",
      "Application events are saved with the record change in the same database transaction.",
    ) +
    `<section class="panel"><div class="panel-heading"><h2>Recent audit events</h2><span class="tag">Latest 50</span></div>${table(
      ["Event", "Record", "Details", "Recorded at"],
      state.data.events
        .filter(matches)
        .map(
          (e) =>
            `<tr><td>${escapeHTML(e.action.replace("_", " "))}</td><td>${escapeHTML(e.entity)} #${e.entity_id}</td><td class="ticket-title">${escapeHTML(e.detail)}</td><td>${escapeHTML(e.occurred_at.replace("T", " ").replace("+00:00", " UTC"))}</td></tr>`,
        ),
    )}</section>`
  );
}
function render() {
  if (!state.data) return;
  const labels = {
    overview: "Overview",
    properties: "Properties",
    tenants: "Tenants & leases",
    rent: "Rent & payments",
    maintenance: "Requests & issues",
    assistant: "AI assistant",
    activity: "Activity log",
  };
  $("#navigation").innerHTML = Object.entries(labels)
    .map(
      ([v, label]) =>
        `<button class="nav-button ${v === state.view ? "active" : ""}" data-view="${v}" ${v === state.view ? 'aria-current="page"' : ""}>${icon(v)}${label}${v === "maintenance" ? `<span class="count">${state.data.metrics.open_tickets}</span>` : ""}</button>`,
    )
    .join("");
  $("#breadcrumb").textContent = labels[state.view];
  const searchLabels = {
    overview: "Search your portfolio…",
    properties: "Search property, city or unit…",
    tenants: "Search tenant or email…",
    rent: "Search rent records…",
    maintenance: "Search requests or residents…",
    activity: "Search activity…",
  };
  $("#search").placeholder = searchLabels[state.view] || "Search this view…";
  $("#search").parentElement.hidden = state.view === "assistant";
  $("#snapshot-date").textContent =
    "Reporting date " + dateLabel(state.data.as_of);
  $("#content").innerHTML = (
    { overview, properties, tenants, rent, maintenance, assistant, activity }[
      state.view
    ] || overview
  )();
}

const input = (
  name,
  label,
  type = "text",
  value = "",
  wide = false,
  extra = "",
) =>
  `<div class="field ${wide ? "wide" : ""}"><label for="f-${name}">${label}</label><input id="f-${name}" name="${name}" type="${type}" value="${escapeHTML(value)}" required ${extra}></div>`;
const select = (name, label, options, selected = "") =>
  `<div class="field wide"><label for="f-${name}">${label}</label><select id="f-${name}" name="${name}" required><option value="">Select ${label.toLowerCase()}</option>${options.map(([v, t]) => `<option value="${escapeHTML(v)}" ${String(v) === String(selected) ? "selected" : ""}>${escapeHTML(t)}</option>`).join("")}</select></div>`;
const textarea = (name, label) =>
  `<div class="field wide"><label for="f-${name}">${label}</label><textarea id="f-${name}" name="${name}" required maxlength="2000"></textarea></div>`;

function openForm(kind, id = "") {
  const d = state.data;
  const defaultLeaseEnd = new Date(d.as_of + "T12:00:00Z");
  defaultLeaseEnd.setUTCFullYear(defaultLeaseEnd.getUTCFullYear() + 1);
  defaultLeaseEnd.setUTCDate(defaultLeaseEnd.getUTCDate() - 1);
  state.form = { kind, id: Number(id) || null };
  let fields = "",
    title = "",
    save = "Save record";
  if (kind === "tenant") {
    title = "Add a tenant";
    fields =
      input("name", "Full name", "text", "", true, 'maxlength="100"') +
      input("email", "Email address", "email", "", true, 'maxlength="254"');
  }
  if (kind === "property") {
    title = "Add a property";
    fields =
      input("name", "Property name", "text", "", true) +
      input("address", "Street address", "text", "", true) +
      input("city", "City", "text", "", true);
  }
  if (kind === "unit") {
    title = "Add a unit";
    fields =
      select(
        "property_id",
        "Property",
        d.properties.map((p) => [p.id, p.name]),
        id,
      ) +
      input("label", "Unit label", "text", "", false, 'maxlength="40"') +
      input(
        "bedrooms",
        "Bedrooms",
        "number",
        "1",
        false,
        'min="0" max="20" step="1"',
      ) +
      input(
        "rent",
        "Monthly rent (AED)",
        "number",
        "",
        true,
        'min="0.01" max="1000000" step="0.01"',
      );
  }
  if (kind === "lease") {
    title = "Create a lease";
    fields =
      select(
        "tenant_id",
        "Tenant",
        d.tenants.map((t) => [t.id, t.name]),
      ) +
      select(
        "unit_id",
        "Unit",
        d.units.map((u) => [u.id, u.property_name + " · Unit " + u.label]),
        id,
      ) +
      input("start_date", "Start date", "date", d.as_of) +
      input(
        "end_date",
        "End date",
        "date",
        defaultLeaseEnd.toISOString().slice(0, 10),
      ) +
      input(
        "rent",
        "Monthly rent (AED)",
        "number",
        id ? d.units.find((u) => u.id === Number(id)).rent_minor / 100 : "",
        true,
        'min="0.01" max="1000000" step="0.01"',
      );
  }
  if (kind === "invoice") {
    title = "Create a rent charge";
    fields =
      select(
        "lease_id",
        "Lease",
        d.leases.map((l) => [
          l.id,
          l.tenant_name + " · " + l.property_name + " " + l.unit_label,
        ]),
      ) +
      input("period", "Rent period", "month", d.as_of.slice(0, 7)) +
      input("due_date", "Due date", "date", d.as_of);
  }
  if (kind === "payment") {
    title = "Record a payment";
    save = "Record payment";
    const open = d.invoices.filter((i) => i.balance_minor > 0);
    const invoice = open.find((i) => i.id === Number(id));
    fields =
      select(
        "invoice_id",
        "Rent charge",
        open.map((i) => [
          i.id,
          i.tenant_name +
            " · " +
            i.period +
            " · " +
            moneyLabel(i.balance_minor) +
            " outstanding",
        ]),
        id,
      ) +
      input(
        "amount",
        "Amount received (AED)",
        "number",
        invoice ? invoice.balance_minor / 100 : "",
        false,
        'min="0.01" max="1000000" step="0.01"',
      ) +
      input(
        "paid_date",
        "Payment date",
        "date",
        d.as_of,
        false,
        `max="${d.as_of}"`,
      ) +
      input(
        "reference",
        "Unique payment reference",
        "text",
        "",
        true,
        'maxlength="100"',
      );
  }
  if (kind === "ticket") {
    title = "Report a unit issue";
    save = "Create request";
    fields =
      select(
        "unit_id",
        "Property and unit",
        d.units.map((u) => [
          u.id,
          u.property_name +
            " · Unit " +
            u.label +
            " · " +
            (currentLease(u.id)?.tenant_name || "Vacant"),
        ]),
        id,
      ) +
      `<p class="field wide section-description">Service work can be reported for vacant units. Payment issues require a current tenant.</p>` +
      input("title", "Request title", "text", "", true, 'maxlength="140"') +
      select(
        "category",
        "Request type",
        [
          "general",
          "air_conditioning",
          "plumbing",
          "electrical",
          "payment",
        ].map((x) => [x, categoryLabel(x)]),
        "general",
      ) +
      select(
        "priority",
        "Priority",
        ["normal", "high", "urgent"].map((x) => [
          x,
          x[0].toUpperCase() + x.slice(1),
        ]),
        "normal",
      ) +
      textarea("description", "What needs attention?");
  }
  if (kind === "resolve") {
    title = "Resolve request";
    save = "Mark resolved";
    fields =
      `<div class="field wide"><strong>${escapeHTML(d.tickets.find((t) => t.id === Number(id)).title)}</strong></div>` +
      textarea("resolution", "Work completed and outcome");
  }
  if (kind === "end-lease") {
    title = "End lease";
    save = "End lease";
    fields =
      input(
        "end_date",
        "Actual end date",
        "date",
        d.as_of,
        true,
        `max="${d.as_of}"`,
      ) +
      `<div class="field wide"><small>The lease and its financial history remain in the system. Dates are inclusive.</small></div>`;
  }
  $("#cancel-modal").textContent = "Cancel";
  $("#modal-title").textContent = title;
  $("#form-fields").innerHTML = `<div class="form-grid">${fields}</div>`;
  $("#form-error").textContent = "";
  $("#save-record").textContent = save;
  $("#save-record").hidden = false;
  $("#modal").showModal();
}
function details(kind, id) {
  const d = state.data;
  state.form = null;
  let title, html;
  if (kind === "tenant-detail") {
    const t = d.tenants.find((t) => t.id === id);
    const leases = d.leases.filter((l) => l.tenant_id === id);
    title = t.name;
    html = `<div class="detail-summary"><div><small>Email</small>${escapeHTML(t.email)}</div><div><small>Resident number</small>T-${String(t.id).padStart(3, "0")}</div></div><h3>Lease history</h3>${leases.map((l) => `<p class="section-description">${escapeHTML(l.property_name)} · Unit ${escapeHTML(l.unit_label)}<br>${dateLabel(l.start_date)} – ${dateLabel(l.end_date)} · ${moneyLabel(l.rent_minor)} / month</p><p>${l.status === "active" ? smallButton("End lease", "end-lease", l.id) : badge("ended")}</p>`).join("") || '<p class="section-description">No lease has been created for this tenant.</p>'}`;
  } else {
    const t = d.tickets.find((t) => t.id === id);
    title = t.title;
    html = `<div class="detail-summary"><div><small>Resident</small>${escapeHTML(t.tenant_name || "Unit service")}</div><div><small>Unit</small>${escapeHTML(t.property_name)} ${escapeHTML(t.unit_label)}</div><div><small>Priority</small>${badge(t.priority)}</div><div><small>Status</small>${badge(t.status)}</div></div><p class="section-description">${escapeHTML(t.description)}</p>${t.resolution ? `<h3>Resolution</h3><p class="section-description">${escapeHTML(t.resolution)}</p>` : ""}<h3>Request history</h3><ul class="detail-history">${
      d.events
        .filter((e) => e.entity === "ticket" && e.entity_id === id)
        .map(
          (e) =>
            `<li>${escapeHTML(e.detail)} · ${escapeHTML(e.occurred_at.slice(0, 10))}</li>`,
        )
        .join("") || "<li>No recent event in the latest 50 events.</li>"
    }</ul>`;
  }
  $("#cancel-modal").textContent = "Close";
  $("#modal-title").textContent = title;
  $("#form-fields").innerHTML = html;
  $("#form-error").textContent = "";
  $("#save-record").hidden = true;
  $("#modal").showModal();
}
async function mutate(path, data, method = "POST") {
  const response = await fetch("/api/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      "X-Requested-With": "Maison",
    },
    body: JSON.stringify(data),
  });
  const result = await response.json();
  if (!response.ok)
    throw new Error(result.error || "The change could not be saved.");
  return result;
}
function toast(message) {
  $("#toast").textContent = message;
  $("#toast").hidden = false;
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => {
    $("#toast").hidden = true;
  }, 3500);
}
document.addEventListener("click", async (event) => {
  const nav = event.target.closest("[data-view]");
  if (nav) {
    navigate(nav.dataset.view);
    return;
  }
  const tab = event.target.closest("[data-tab]");
  if (tab) {
    state.tab = tab.dataset.tab;
    render();
    return;
  }
  const el = event.target.closest("[data-action]");
  if (!el) return;
  const { action, id } = el.dataset;
  if (action === "tenant-lease") {
    openForm("lease");
    $("#f-tenant_id").value = id;
    return;
  }
  if (action === "unit-ai") {
    state.aiUnit = Number(id);
    navigate("assistant");
    return;
  }
  if (action === "ai-example") {
    state.aiMessage = el.dataset.message;
    render();
    return;
  }
  if (action === "ai-review") {
    const draft = state.aiResult?.draft;
    if (!draft) return;
    openForm("ticket", draft.unit_id);
    for (const field of ["title", "description", "category", "priority"])
      $("#f-" + field).value = draft[field];
    return;
  }
  if (action === "reload") {
    load();
    return;
  }
  if (action === "export") {
    location.href = "/api/ledger.csv";
    return;
  }
  if (action === "property-filter") {
    state.filter = id;
    render();
    return;
  }
  if (action.endsWith("-detail")) {
    details(action, Number(id));
    return;
  }
  if (action === "ticket-status") {
    const ticket = state.data.tickets.find((t) => t.id === Number(id));
    el.disabled = true;
    try {
      await mutate(
        "tickets/" + id,
        { status: ticket.status === "open" ? "in_progress" : "open" },
        "PATCH",
      );
      await load();
      toast("Request status updated.");
    } catch (error) {
      toast(error.message);
      el.disabled = false;
    }
    return;
  }
  if ($("#modal").open) $("#modal").close();
  openForm(action, id);
});
$("#search").addEventListener("input", (event) => {
  state.query = event.target.value.trim().toLowerCase();
  render();
});
document.addEventListener("change", (event) => {
  if (event.target.id === "team-filter") {
    state.team = event.target.value;
    render();
  }
  if (event.target.id === "view-filter") {
    state.filter = event.target.value;
    render();
  }
  if (event.target.name === "context_unit")
    state.aiUnit = Number(event.target.value) || null;
  if (event.target.name === "unit_id" && state.form?.kind === "lease") {
    const unit = state.data.units.find(
      (u) => u.id === Number(event.target.value),
    );
    if (unit) $("#f-rent").value = unit.rent_minor / 100;
  }
  if (event.target.name === "invoice_id" && state.form?.kind === "payment") {
    const invoice = state.data.invoices.find(
      (i) => i.id === Number(event.target.value),
    );
    if (invoice) $("#f-amount").value = invoice.balance_minor / 100;
  }
});
$("#record-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.form) return;
  const { kind, id } = state.form;
  const data = Object.fromEntries(new FormData(event.target));
  for (const field of [
    "property_id",
    "unit_id",
    "tenant_id",
    "lease_id",
    "invoice_id",
    "bedrooms",
  ])
    if (field in data) data[field] = Number(data[field]);
  const endpoints = {
    tenant: "tenants",
    property: "properties",
    unit: "units",
    lease: "leases",
    invoice: "invoices",
    payment: "payments",
    ticket: "tickets",
    resolve: "tickets/" + id,
    "end-lease": "leases/" + id + "/end",
  };
  if (kind === "ticket") {
    data.tenant_id = currentLease(data.unit_id)?.tenant_id ?? null;
  }

  if (kind === "resolve") data.status = "resolved";
  $("#save-record").disabled = true;
  $("#form-error").textContent = "";
  try {
    await mutate(
      endpoints[kind],
      data,
      ["resolve", "end-lease"].includes(kind) ? "PATCH" : "POST",
    );
    $("#modal").close();
    await load();
    if (kind === "ticket") {
      state.aiResult = null;
      state.aiMessage = "";
      state.team = data.category === "payment" ? "Accounts" : "Maintenance";
      navigate("maintenance");
    }
    toast(
      kind === "ticket"
        ? "Added to the " +
            (data.category === "payment" ? "Accounts" : "Maintenance") +
            " queue."
        : "Saved. Your workspace is up to date.",
    );
  } catch (error) {
    $("#form-error").textContent = error.message;
  } finally {
    $("#save-record").disabled = false;
  }
});
for (const id of ["close-modal", "cancel-modal"])
  $("#" + id).addEventListener("click", () => $("#modal").close());
window.addEventListener("hashchange", () => {
  const v = location.hash.slice(1);
  if (v !== state.view) navigate(v);
});
state.view = [
  "overview",
  "properties",
  "tenants",
  "rent",
  "maintenance",
  "assistant",
  "activity",
].includes(location.hash.slice(1))
  ? location.hash.slice(1)
  : "overview";
load();

function assistant() {
  const d = state.data,
    result = state.aiResult;
  return (
    heading(
      "AI ASSISTANT",
      "How can I help with your units?",
      "Describe a service or payment issue. Review the draft, then send it to the right team.",
    ) +
    `<div class="ai-layout"><div class="request-flow"><span>1 · Describe the issue</span><span>2 · Review the draft</span><span>3 · Send to the team</span></div>
 <section class="panel"><form id="assistant-form"><div class="form-grid">${select(
   "context_unit",
   "Property and unit",
   d.units.map((u) => [
     u.id,
     u.property_name + " · Unit " + u.label + " · " + u.city,
   ]),
   state.aiUnit || "",
 )}
 <div class="field wide"><label for="ai-message">What do you need?</label><textarea id="ai-message" name="message" placeholder="The air conditioner is not cooling. Please arrange a repair." maxlength="2000" required>${escapeHTML(state.aiMessage || "")}</textarea></div></div>
 <div class="ai-examples">${["The air conditioning is not cooling.", "My rent transfer has not been confirmed.", "What is the outstanding balance?"].map((m) => `<button type="button" class="button secondary small" data-action="ai-example" data-message="${escapeHTML(m)}">${escapeHTML(m)}</button>`).join("")}</div>
 <div class="form-actions"><button class="button primary" type="submit" ${state.aiLoading ? "disabled" : ""}>${state.aiLoading ? "Preparing your answer…" : "Ask assistant"}</button></div><p class="ai-footnote">AI can make mistakes. Review each draft before sending. Chat does not record payments or change balances.</p></form></section>
 ${state.aiError ? `<section class="panel ai-result ai-error" role="alert">${escapeHTML(state.aiError)}</section>` : ""}
 ${result ? `<section class="panel ai-result" aria-live="polite"><span class="eyebrow">ASSISTANT</span><p>${escapeHTML(result.answer)}</p>${result.draft ? `<p><strong>Send to: ${escapeHTML(result.team)}</strong><br>${escapeHTML(result.draft.title)}</p>${button("Review request", "ai-review", "", true)}` : ""}</section>` : ""}</div>`
  );
}
document.addEventListener("submit", async (event) => {
  if (event.target.id !== "assistant-form") return;
  event.preventDefault();
  if (state.aiLoading) return;
  const fields = new FormData(event.target);
  state.aiMessage = String(fields.get("message") || "");
  state.aiUnit = Number(fields.get("context_unit")) || null;
  state.aiLoading = true;
  state.aiError = "";
  state.aiResult = null;
  render();
  try {
    state.aiResult = await mutate("assistant", {
      message: state.aiMessage,
      unit_id: state.aiUnit,
    });
  } catch (error) {
    state.aiError = error.message;
  } finally {
    state.aiLoading = false;
    render();
  }
});
