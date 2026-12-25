// A chart's SVG as a PNG, for X, which takes pictures but not SVG. Kept apart from the rest because its parts (the
// renderer's WebAssembly and the font) are files only the Worker's build can import; loaded when a picture is needed.
import { initWasm, Resvg } from "../vendor/resvg/resvg.js";
import wasm from "../vendor/resvg/resvg.wasm";
import regular from "../vendor/inter/Inter-Regular.bin";
import semibold from "../vendor/inter/Inter-SemiBold.bin";

let ready = null;
export async function toPng(svg) {
  if (!ready) ready = initWasm(wasm).catch((e) => { ready = null; throw e; });
  await ready;
  const r = new Resvg(svg, { font: { fontBuffers: [new Uint8Array(regular), new Uint8Array(semibold)], loadSystemFonts: false, defaultFontFamily: "Inter" } });
  return r.render().asPng();
}
