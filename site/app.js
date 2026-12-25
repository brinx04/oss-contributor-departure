const KINDS = [
  ["lasting", "Lasting departure"],
  ["break", "Break"],
  ["stayed", "Stayed"],
];
const percent = (share, digits = 0) => `${(share * 100).toFixed(digits)}%`;
const capital = (text) => text[0].toUpperCase() + text.slice(1);
const find = (id) => document.getElementById(id);

function element(tag, { text, className, ...attributes } = {}, children = []) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

function withTooltip(node, text) {
  const tooltip = find("tooltip");
  const show = () => {
    const box = node.getBoundingClientRect();
    tooltip.textContent = text;
    tooltip.hidden = false;
    const left = Math.min(box.left, window.innerWidth - tooltip.offsetWidth - 8);
    tooltip.style.left = `${Math.max(8, left)}px`;
    tooltip.style.top = `${Math.max(8, box.top - tooltip.offsetHeight - 6)}px`;
  };
  const hide = () => (tooltip.hidden = true);
  node.tabIndex = 0;
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", text);
  node.addEventListener("pointerenter", show);
  node.addEventListener("pointerleave", hide);
  node.addEventListener("focus", show);
  node.addEventListener("blur", hide);
  return node;
}

function legend(target, kinds) {
  target.replaceChildren(
    ...kinds.map(([kind, label]) => element("li", {}, [element("i", { className: kind }), label])),
  );
}

function tableView(title, header, rows) {
  const cells = (tag, values) => values.map((text) => element(tag, { text }));
  const table = element("table", {}, [
    element("thead", {}, [element("tr", {}, cells("th", header))]),
    element("tbody", {}, rows.map((row) => element("tr", {}, cells("td", row)))),
  ]);
  return element("details", {}, [
    element("summary", { text: title }),
    element("div", { className: "scroll" }, [table]),
  ]);
}

function drawAlerts(data, rate) {
  const { model, rule } = data.chosen;
  const rows = [model, rule].map((method) => {
    const result = data.alerts[method][rate];
    const segments = KINDS.filter(([kind]) => result[kind] > 0).map(([kind, label]) => {
      const share = percent(result[kind]);
      // The label is dropped when the block is too narrow; the tooltip and table keep the value.
      const text = result[kind] >= 0.1 ? share : "";
      const node = element("div", { className: `segment ${kind}`, text });
      if (!text) node.style.padding = "0";
      node.style.flex = `${result[kind]} 1 0`;
      return withTooltip(node, `${share} ${label.toLowerCase()}`);
    });
    return element("div", { className: "row" }, [
      element("div", { className: "row-label" }, [
        element("span", { text: capital(method) }),
        element("span", { text: `finds ${percent(result.recall)} of lasting departures` }),
      ]),
      element("div", { className: "segments" }, segments),
    ]);
  });
  find("alert-bars").replaceChildren(...rows);
  find("rate-value").textContent = `${rate}%`;
  const { alerts, lasting } = data.alerts[model][rate];
  find("alert-note").textContent =
    `${alerts.toLocaleString("en")} alerts by ${model}, and ${percent(lasting)} were lasting ` +
    `departures. Flagging people at random would give ${percent(data.base_rate, 1)}.`;
}

function drawActivity(data) {
  const bands = data.risk_by_activity;
  const largest = Math.max(...bands.map((band) => band.lasting + band.break));
  const rows = bands.map((band) => {
    const total = band.lasting + band.break;
    const bars = ["lasting", "break"].map((kind) => {
      const node = element("div", { className: `bar ${kind}${kind === "break" ? " end" : ""}` });
      node.style.width = `${(band[kind] / largest) * 85}%`;
      const label = kind === "lasting" ? "lasting departure" : "break";
      return withTooltip(node, `${percent(band[kind], 1)} ${label}, ${band.weeks} active weeks`);
    });
    return element("div", { className: "bar-row" }, [
      element("span", { text: band.weeks }),
      element("div", { className: "track" }, [
        ...bars,
        element("span", { className: "bar-total", text: total < 0.01 ? "<1%" : percent(total) }),
      ]),
    ]);
  });
  const table = tableView(
    "Show as a table",
    ["Active weeks", "People", "Lasting departure", "Break"],
    bands.map((b) => [b.weeks, b.people, percent(b.lasting, 1), percent(b.break, 1)]),
  );
  find("activity-bars").replaceChildren(...rows);
  find("activity-bars").closest("section").append(table);
}

function drawIntro(data) {
  const { lasting, break: breaks } = data.outcomes;
  find("lead").textContent =
    `When an active open-source contributor goes quiet for 90 days, it is more often ` +
    `${breaks > lasting ? "a break than a goodbye" : "a goodbye than a break"}: ` +
    `${percent(breaks / (breaks + lasting))} were back before a full year had passed.`;
  find("scope").textContent =
    `${data.snapshots.toLocaleString("en")} monthly snapshots of ` +
    `${data.people.toLocaleString("en")} people in ${data.projects} projects the model had never ` +
    `seen, ${data.first_snapshot} to ${data.last_snapshot}.`;
}

function alertTable(data) {
  const { model, rule } = data.chosen;
  const rows = [5, 10, 15, 20, 25, 30].flatMap((rate) =>
    [model, rule].map((method) => {
      const r = data.alerts[method][rate];
      return [`${rate}%`, capital(method), ...KINDS.map(([k]) => percent(r[k], 1)), percent(r.recall, 1)];
    }),
  );
  const header = ["Flagged", "Method", ...KINDS.map(([, label]) => label), "Departures found"];
  return tableView("Show as a table", header, rows);
}

try {
  const response = await fetch("data.json");
  if (!response.ok) throw new Error(`data.json returned ${response.status}`);
  const data = await response.json();
  drawIntro(data);
  legend(find("alert-legend"), KINDS);
  legend(find("activity-legend"), KINDS.slice(0, 2));
  drawAlerts(data, find("rate").value);
  drawActivity(data);
  find("rate").addEventListener("input", (event) => drawAlerts(data, event.target.value));
  find("alert-note").after(alertTable(data));
} catch (error) {
  find("lead").textContent = "The results could not be loaded. Please reload the page.";
  console.error(error);
}
