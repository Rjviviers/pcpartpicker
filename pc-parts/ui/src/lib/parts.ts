export type Spec = Record<string, string | number | boolean | string[] | undefined>
export type Row = {
  key: string; type: string; id: string; title: string; item: string; price: number | null; price_text: string
  check: boolean; condition: string; age: string; warranty: string; reason: string; location: string; tag: string
  posted: string; link: string; clash: string[]; meets: "yes" | "check" | "no"; why: string[]; spec: Spec
}
export type Part = Row & { paid: number | null; now: number | null; listed: boolean }
export type Note = { level: "problem" | "check" | "ok" | "todo"; text: string }
export type Wants = {
  socket?: string; gpu?: string[] | string; ddr?: number; ram_gb?: number; ram_speed?: number
  storage_kind?: string; storage_gb?: number; max?: Record<string, number | null>
}
export type Status = { running: boolean; step: string; done: number; total: number; pages: number; errors: string[] }
export type Data = {
  listings: Row[]; updated: Record<string, string | null>; status: Status; wants: Wants; picks: string[]; notes: Note[]
  build: { budget: number | null; parts: Part[]; checks: Note[]; total: number; unpriced: number }
  options: { sockets: string[]; brands: string[]; gpus: string[] }
}
export type Change = (body: object) => Promise<boolean>

export const rand = (n: number) => "R" + String(n).replace(/\B(?=(\d{3})+$)/g, " ")
export const plural = (n: number, word: string, many = word + "s") => `${n} ${n === 1 ? word : many}`
export const isReseller = (r: Row) => r.tag === "Reseller" || /\breseller\b/i.test(r.reason || "")
export const safeLink = (r: Row) => (r.link.startsWith("https://carbonite.co.za/") ? r.link : undefined)
export const titleAddsInfo = (r: Row) => {
  const title = r.title.toLowerCase()
  return r.title !== r.item && (r.type.startsWith("Combo") ||
    !r.item.toLowerCase().split(/[^a-z0-9]+/).some((w) => w.length > 2 && title.includes(w)))
}
export function day(s: string) {
  const d = new Date(s)
  if (isNaN(+d)) return ""
  const n = Math.floor((Date.now() - +d) / 864e5)
  return n < 1 ? "Today" : n < 2 ? "Yesterday" : n < 60 ? `${n} days ago`
    : d.toLocaleDateString(undefined, { month: "short", year: "numeric" })
}

type Value = string | number | boolean
// `least`: choosing a value also lets bigger ones through. `many`: several can be chosen
export type Facet = { key: string; name: string; show?: (v: Value) => string; least?: boolean; many?: boolean }
const SIZES = ["ITX", "mATX", "ATX", "E-ATX"]
const ddr = (v: Value) => "DDR" + v
const size = (v: Value) => (Number(v) >= 1000 ? Number(v) / 1000 + " TB" : v + " GB")
export const FACETS: Record<string, Facet[]> = {
  CPU: [{ key: "socket", name: "Socket" }, { key: "graphics", name: "Built-in graphics", show: (v) => (v ? "Yes" : "No") }],
  Motherboard: [{ key: "socket", name: "Socket" }, { key: "ddr", name: "Memory type", show: ddr },
    { key: "size", name: "Size" }, { key: "chip", name: "Chipset" }],
  Memory: [{ key: "ddr", name: "Type", show: ddr }, { key: "speed", name: "Speed", show: (v) => v + " MHz", least: true },
    { key: "gb", name: "Total size", show: size, least: true }, { key: "form", name: "Made for" }],
  GPU: [{ key: "model", name: "Model", many: true }, { key: "brand", name: "Brand", many: true },
    { key: "vram", name: "Graphics memory", show: size, least: true }],
  Storage: [{ key: "kind", name: "Type" }, { key: "gb", name: "Size", show: size, least: true }],
  "Power supply": [{ key: "watts", name: "Power", show: (v) => v + " W", least: true }],
  Case: [{ key: "fits", name: "Takes motherboard", show: (v) => SIZES[Number(v)], least: true }],
  Cooling: [{ key: "kind", name: "Type" }, { key: "sockets", name: "Fits socket", show: (v) => (v === "LGA115" ? "LGA115x" : String(v)) }],
}
export function values(r: Row, key: string): Value[] {
  const s = r.spec
  if (key === "form") return [s.laptop ? "Laptop" : s.server ? "Server" : "Desktop"]
  if (key === "fits") return s.max ? [SIZES.indexOf(String(s.max))] : []
  return [s[key]].flat().filter((v): v is Value => v !== undefined)
}
export const sortValues = (key: string, vs: Value[]) => vs.sort((a, b) =>
  typeof a === "number" && typeof b === "number" ? a - b
    : key === "size" ? SIZES.indexOf(String(a)) - SIZES.indexOf(String(b))
      : String(a).localeCompare(String(b), undefined, { numeric: true }))
export type Chosen = Record<string, string> // facet key -> JSON of the value (a list for `many`), null for "Not stated"
export const passes = (r: Row, chosen: Chosen) => (FACETS[r.type] || []).every(({ key, least }) => {
  if (!chosen[key]) return true
  const want = JSON.parse(chosen[key]), have = values(r, key)
  return Array.isArray(want) ? have.some((v) => want.includes(v)) || (want.includes(null) && !have.length)
    : want === null ? !have.length : have.some((v) => (least ? v >= want : v === want))
})
export const facts = (r: Row) => (FACETS[r.type] || []).flatMap(({ key, show = String }) => values(r, key).map((v) =>
  key === "graphics" ? (v ? "Built-in graphics" : "No built-in graphics")
    : key === "fits" ? "Takes " + show(v) : key === "form" && v === "Desktop" ? "" : show(v))).filter(Boolean)
