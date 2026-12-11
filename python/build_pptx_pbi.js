// Build report/HR Employee Survey Dashboard.pptx: the four Power BI pages rebuilt as editable PowerPoint slides.
// Positions, text and cards come from the Power BI report files (via report/pptx_spec.json); charts are native PowerPoint
// charts and the department grid is a real table, all filled with the validated figures, so everything can be edited.
// Run: python3 python/build_pptx_spec.py && node python/build_pptx_pbi.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const SPEC = JSON.parse(fs.readFileSync(path.join(ROOT, "report", "pptx_spec.json"), "utf8"));
const RES = path.join(ROOT, "powerbi", "project", "HRSurvey.Report", "StaticResources", "RegisteredResources");
const C = { wine: "7A1E48", rose: "D9A0B8", blush: "F6E3EB", greyD: "5F5A66", greyL: "BDB7C0", ink: "22202A", sub: "4A4450",
            white: "FFFFFF", page: "F5F2F3", edge: "E8D9E0", grid: "EEE6EA" };
const FONT = "Aptos";
const THEME = { name: "HR survey wine", headFontFace: FONT, bodyFontFace: FONT,
  colors: { dk1: C.ink, lt1: C.white, dk2: C.wine, lt2: C.page, accent1: C.wine, accent2: C.rose, accent3: C.greyD,
            accent4: C.greyL, accent5: "9B3F68", accent6: C.sub, hlink: C.wine, folHlink: C.sub } };
const RESP = { "Strongly Disagree": C.greyD, Disagree: C.greyL, Agree: C.rose, "Strongly Agree": C.wine };

// Power BI canvas is 1600 x 1000 px; the slide is 20 x 12.5 in, so 80 px = 1 inch.
const PX = 80, FS = 1.1;
const X = (v) => v / PX;
const pt = (s) => Math.round(s * FS * 10) / 10;
const hex = (c) => c.replace("#", "").toUpperCase();

function card(slide, it, name) {
  slide.addShape("roundRect", { x: X(it.x), y: X(it.y), w: X(it.w), h: X(it.h), rectRadius: 0.08, objectName: name,
    fill: { color: hex(it.fill || "#FFFFFF") }, line: { color: C.edge, width: 0.75 } });
}

function textbox(slide, it, n) {
  const boxed = it.fill !== undefined;
  if (boxed) card(slide, it, `Panel ${n}`);
  const runs = [];
  it.paragraphs.forEach((p, i) => p.forEach((r, j) => runs.push({ text: r.text, options: {
    fontSize: pt(r.size), bold: r.bold, color: hex(r.color), fontFace: FONT,
    breakLine: j === p.length - 1 && i < it.paragraphs.length - 1 } })));
  const m = boxed ? [X(10) * 72, X(16) * 72, X(8) * 72, X(16) * 72] : [X(2) * 72, X(4) * 72, X(2) * 72, X(4) * 72];
  slide.addText(runs, { x: X(it.x), y: X(it.y), w: X(it.w), h: X(it.h), margin: m, valign: boxed ? "top" : "middle",
    isTextBox: true, fit: "none", paraSpaceAfter: 2, objectName: `Text ${n}` });
}

function heading(slide, it, n) {
  card(slide, Object.assign({ fill: "#FFFFFF" }, it), `Visual panel ${n}`);
  slide.addText([{ text: it.title, options: { fontSize: pt(16), bold: true, color: C.ink, breakLine: true } },
                 { text: it.subtitle, options: { fontSize: pt(12), color: C.sub } }],
    { x: X(it.x + 12), y: X(it.y + 8), w: X(it.w - 24), h: X(84), margin: 0, valign: "top", isTextBox: true, fontFace: FONT,
      objectName: `Visual title ${n}` });
  return it.y + 94;
}

function chart(pptx, slide, it, n) {
  const c = it.chart;
  const top = heading(slide, it, n);
  if (c.kind === "table") return table(slide, it, top, n);
  const box = { x: X(it.x + 8), y: X(top), w: X(it.w - 16), h: X(it.h - (top - it.y) - 8) };
  const data = c.series.map((s) => ({ name: s.name, labels: c.labels, values: s.values }));
  const opts = Object.assign({}, box, {
    objectName: `Chart ${n}`, barDir: "bar", catAxisOrientation: "maxMin", valAxisHidden: true, valGridLine: { style: "none" },
    catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false, catAxisLabelColor: C.ink,
    catAxisLabelFontSize: pt(12), catAxisLabelFontFace: FONT, showValue: true, dataLabelFormatCode: "0%", dataLabelFontSize: pt(12),
    dataLabelFontFace: FONT, dataLabelColor: C.ink, dataLabelFontBold: true, valAxisMinVal: 0, legendFontFace: FONT,
    legendFontSize: pt(12), legendColor: C.ink, legendPos: "t",
    plotArea: { fill: { color: C.white, transparency: 100 } }, chartArea: { fill: { color: C.white, transparency: 100 } } });
  if (c.kind === "stack") {
    Object.assign(opts, { barGrouping: "percentStacked", showLegend: true, dataLabelPosition: "ctr", barGapWidthPct: 40,
      chartColors: c.series.map((s) => RESP[s.name]), valAxisMaxVal: 1 });
    slide.addChart(pptx.ChartType.bar, data, opts);
    return;
  }
  Object.assign(opts, { dataLabelPosition: "outEnd", barGapWidthPct: 45, valAxisMaxVal: 1.12, showLegend: !!c.legend });
  opts.chartColors = c.series.length === 1 ? c.labels.map((l) => (l === c.highlight ? C.wine : C.rose)) : [C.wine, C.greyL];
  slide.addChart(pptx.ChartType.bar, data, opts);
}

// shade a cell from rose (low) to white (high), the same scale as the Power BI matrix
function shade(v) {
  const stops = [[0.25, [0xC9, 0x62, 0x8A]], [0.7, [0xF3, 0xD3, 0xE0]], [1, [0xFF, 0xFF, 0xFF]]];
  const x = Math.max(0.25, Math.min(1, v));
  const i = x <= 0.7 ? 0 : 1, [a, ca] = stops[i], [b, cb] = stops[i + 1], t = (x - a) / (b - a);
  return ca.map((c0, k) => Math.round(c0 + (cb[k] - c0) * t).toString(16).padStart(2, "0")).join("").toUpperCase();
}

function table(slide, it, top, n) {
  const c = it.chart, first = 190, w = (it.w - 24 - first) / c.cols.length;
  const head = [{ text: "Department", options: { bold: true, fontSize: pt(11), color: C.ink, fill: { color: C.white }, valign: "bottom" } }]
    .concat(c.cols.map((t) => ({ text: t, options: { bold: true, fontSize: 12, color: C.ink, align: "center", fill: { color: C.white }, valign: "bottom" } })));
  const rows = c.rows.map((d, r) => [{ text: d, options: { fontSize: pt(11), color: C.ink, fill: { color: C.white } } }]
    .concat(c.values[r].map((v) => ({ text: `${Math.round(v * 100)}%`, options: { fontSize: pt(11), color: C.ink, align: "center",
      bold: d === "Sheriff's Department", fill: { color: shade(v) } } }))));
  const avail = it.h - (top - it.y) - 10, rh = X(avail / (rows.length + 2));
  slide.addTable([head].concat(rows), { x: X(it.x + 12), y: X(top), w: X(it.w - 24), colW: [X(first)].concat(c.cols.map(() => X(w))),
    rowH: [rh * 2].concat(rows.map(() => rh)), fontFace: FONT, margin: 0.04, valign: "middle",
    border: { type: "solid", pt: 0.75, color: C.white }, objectName: `Department table ${n}` });
}

function kpi(slide, it, n) {
  card(slide, Object.assign({ fill: "#FFFFFF" }, it), `KPI card ${n}`);
  const icon = 44, cy = it.y + (it.h - icon) / 2;
  slide.addImage({ path: path.join(RES, it.icon), x: X(it.x + 14), y: X(cy), w: X(icon), h: X(icon), altText: `${it.label} icon`,
    objectName: `KPI icon ${n}` });
  // Label row first, value row below. Every label box has the same height so values line up across cards.
  const labelH = 34, valueH = 42, top = it.y + (it.h - labelH - valueH) / 2;
  slide.addText(it.label, { x: X(it.x + 70), y: X(top), w: X(it.w - 80), h: X(labelH), margin: 0, valign: "bottom",
    fontSize: pt(13), bold: true, color: C.ink, isTextBox: true, fontFace: FONT, objectName: `KPI label ${it.label}` });
  slide.addText(it.value, { x: X(it.x + 70), y: X(top + labelH), w: X(it.w - 80), h: X(valueH), margin: 0, valign: "top",
    fontSize: pt(it.size), bold: true, color: C.wine, isTextBox: true, fontFace: FONT, objectName: `KPI value ${it.label}` });
}

function shape(slide, it, n) {
  slide.addShape("rect", { x: X(it.x), y: X(it.y), w: X(it.w), h: X(it.h), fill: { color: hex(it.fill) }, line: { type: "none" },
    objectName: `Banner ${n}` });
}

function image(slide, it, n) {
  let top = it.y, h = it.h;
  if (it.title) {
    card(slide, Object.assign({ fill: "#FFFFFF" }, it), `Image panel ${n}`);
    slide.addText(it.title, { x: X(it.x + 12), y: X(it.y + 8), w: X(it.w - 24), h: X(30), fontSize: pt(16), bold: true,
      color: C.ink, margin: 0, isTextBox: true, fontFace: FONT, objectName: `Image title ${n}` });
    top += 44; h -= 52;
  }
  slide.addImage({ path: path.join(RES, it.image), x: X(it.x + (it.title ? 10 : 0)), y: X(top), w: X(it.w - (it.title ? 20 : 0)), h: X(h),
    sizing: { type: "contain", w: X(it.w - (it.title ? 20 : 0)), h: X(h) }, altText: it.title || "Data set icon", objectName: `Image ${n}` });
}

(async () => {
  const pptx = new pptxgen();
  pptx.defineLayout({ name: "PBI", width: 20, height: 12.5 });
  pptx.layout = "PBI";
  pptx.theme = { headFontFace: FONT, bodyFontFace: FONT };
  pptx.author = "Charity Umoh";
  pptx.title = "HR Employee Survey analysis";
  pptx.defineSlideMaster({ title: "Survey page", background: { color: C.page }, objects: [] });
  for (const pg of SPEC.pages) {
    pptx.addSection({ title: pg.name });
    const slide = pptx.addSlide({ masterName: "Survey page", sectionTitle: pg.name });
    pg.items.forEach((it, i) => {
      if (it.type === "textbox") textbox(slide, it, i);
      else if (it.type === "cardVisual") kpi(slide, it, i);
      else if (it.type === "image") image(slide, it, i);
      else if (it.type === "shape") shape(slide, it, i);
      else chart(pptx, slide, it, i);
    });
  }
  const out = path.join(ROOT, "report", "HR Employee Survey Dashboard.pptx");
  await pptx.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
