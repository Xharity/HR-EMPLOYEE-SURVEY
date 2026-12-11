// KPI and banner icons: a wine line icon inside a soft rose circle, saved as PNG.
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const sharp = require("sharp");
const fi = require("react-icons/fi");
const path = require("path");

const OUT = path.join(__dirname, "..", "images", "icons");
const ICONS = {
  respondents: ["FiUsers", "#7A1E48", "#F6E3EB"], favourable: ["FiThumbsUp", "#7A1E48", "#F6E3EB"],
  strong: ["FiStar", "#7A1E48", "#F6E3EB"], highest: ["FiArrowUpCircle", "#7A1E48", "#F6E3EB"],
  lowest: ["FiArrowDownCircle", "#7A1E48", "#F6E3EB"], dataset: ["FiClipboard", "#FFFFFF", "#9B3F68"],
  alert: ["FiAlertTriangle", "#7A1E48", "#F6E3EB"], compare: ["FiBarChart2", "#7A1E48", "#F6E3EB"],
};
(async () => {
  for (const [name, [icon, colour, bg]] of Object.entries(ICONS)) {
    const glyph = renderToStaticMarkup(React.createElement(fi[icon], { color: colour, size: 120, strokeWidth: 2.2 }));
    const inner = glyph.replace("<svg", '<svg x="68" y="68"');
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><circle cx="128" cy="128" r="124" fill="${bg}"/>${inner}</svg>`;
    await sharp(Buffer.from(svg)).png().toFile(path.join(OUT, `icon_${name}.png`));
  }
  console.log("icons written");
})();
