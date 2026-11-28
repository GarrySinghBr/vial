export function formatDate(iso: string | null | undefined, style: "long" | "short" = "long"): string {
  if (!iso) return "No date";
  const d = new Date(`${iso}T00:00:00`);
  return d.toLocaleDateString(undefined, style === "long"
    ? { day: "numeric", month: "short", year: "numeric" }
    : { month: "short", year: "2-digit" });
}

export function formatNumber(v: number | null | undefined): string {
  if (v === null || v === undefined) return "–";
  return Number(v.toPrecision(6)).toLocaleString(undefined, { maximumFractionDigits: 3 });
}

const SUPERSCRIPT: Record<string, string> = {
  "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
};

/** Readable form of a canonical (UCUM-style) unit: "10*9/L" -> "×10⁹/L". */
export function formatUnit(unit: string | null | undefined): string {
  if (!unit) return "";
  return unit
    .replace(/^10\*(\d+)\//, (_, p: string) => `×10${[...p].map((d) => SUPERSCRIPT[d]).join("")}/`)
    .replace("{1.73_m2}", "1.73 m²")
    .replace(/^uL$|\/uL$/, (m) => m.replace("u", "µ"))
    .replace(/^u(mol|g|IU)\//, "µ$1/");
}

/** Panel names arrive as printed, often in capitals: "CHEMISTRY" -> "Chemistry". */
export function formatPanel(panel: string | null | undefined): string {
  if (!panel) return "";
  return panel === panel.toUpperCase() ? panel.charAt(0) + panel.slice(1).toLowerCase() : panel;
}

export function rangeText(low: number | null, high: number | null, unit?: string | null): string {
  const u = unit ? ` ${formatUnit(unit)}` : "";
  if (low !== null && high !== null) return `${formatNumber(low)}–${formatNumber(high)}${u}`;
  if (high !== null) return `< ${formatNumber(high)}${u}`;
  if (low !== null) return `> ${formatNumber(low)}${u}`;
  return "No range";
}
