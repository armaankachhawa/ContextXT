// Inline SVG symbols. No network fonts or third-party scripts.
const paths = {
  shelf: "M4 4v16M9 4v16m5-15 6 14",
  settings: "M5 7h4m4 0h6M5 17h8m4 0h2M9 7a2 2 0 1 0 4 0 2 2 0 0 0-4 0m4 10a2 2 0 1 0 4 0 2 2 0 0 0-4 0",
  out: "M6 18 18 6M7 6h11v11",
  eye: "M2 12Q12-3 22 12 12 27 2 12ZM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0",
  arrow: "M3 12h17m-7-7 7 7-7 7",
  back: "M21 12H4m7-7-7 7 7 7",
  shield: "M12 2 4 5v6q0 7 8 11 8-4 8-11V5ZM8.5 12l2.5 2.5 5-5",
  chat: "M8 18l-5 3V6q0-3 3-3h12q3 0 3 3v9q0 3-3 3H8ZM8 9h8m-8 4h5",
  refresh: "M20 10a8 8 0 1 0-2 8m2-14v6h-6",
  scan: "M3 8V5q0-2 2-2h3m8 0h3q2 0 2 2v3m0 8v3q0 2-2 2h-3m-8 0H5q-2 0-2-2v-3M4 12h16M9 8h6m-6 8h6",
  edit: "M4 16 17 3l4 4L8 20l-5 1ZM14 6l4 4",
  spark: "M10 3q1 9 9 10-8 1-9 9-1-8-8-9 7-1 8-10ZM19 2v6m-3-3h6",
  file: "M5 2h9l5 5v15H5ZM14 2v6h5M9 12h6m-6 4h5",
  copy: "M9 9h12v12H9ZM5 15H3V3h12v2",
  download: "M12 3v12m-5-5 5 5 5-5M3 16v5h18v-5",
  insert: "M14 4h6v16H4v-6M3 3l12 12m0-8v8H7",
  bookmark: "M6 3h12v18l-6-4-6 4Z",
  key: "M14 14a6 6 0 1 0-4-4l-8 8v4h4v-3h3ZM16 8h.1",
  trash: "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
};
export function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(svg.namespaceURI, "path");
  path.setAttribute("d", paths[name]);
  svg.append(path);
  return svg;
}
document.querySelectorAll("[data-icon]").forEach((el) => el.prepend(icon(el.dataset.icon)));
