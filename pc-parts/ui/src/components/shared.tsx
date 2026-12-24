import { useState, type SelectHTMLAttributes } from "react"
import { CircuitBoard, Cpu, Fan, Gpu, HardDrive, LayoutGrid, MemoryStick, Monitor, PcCase, Zap, type LucideIcon } from "lucide-react"
import { ChevronDown } from "lucide-react"
import { Checkbox } from "@/components/ui/checkbox"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Input } from "@/components/ui/input"
import { cn } from "@/lib/utils"
import { safeLink, type Note, type Row } from "@/lib/parts"

export const ICONS: Record<string, LucideIcon> = {
  "": LayoutGrid, CPU: Cpu, GPU: Gpu, Motherboard: CircuitBoard, Memory: MemoryStick, Storage: HardDrive,
  "Power supply": Zap, Case: PcCase, Cooling: Fan, "Combo / full PC": Monitor,
}

export function PartLink({ row, className }: { row: Row; className?: string }) {
  return <a href={safeLink(row)} target="_blank" rel="noopener noreferrer"
    className={cn("font-semibold underline decoration-border underline-offset-4 [overflow-wrap:anywhere] hover:text-primary", className)}>{row.item}</a>
}

export function Pick({ className, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cn("h-9 min-w-0 rounded-md border border-input bg-card px-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring", className)} {...props} />
}

/** A drop-down where several options can be ticked. */
export function MultiPick<T extends string | null>({ label, groups, value, onChange, className }:
  { label: string; groups: { name?: string; options: { value: T; text: string }[] }[]; value: T[]; onChange: (v: T[]) => void; className?: string }) {
  const all = groups.flatMap((g) => g.options), picked = value.map((v) => all.find((o) => o.value === v)?.text.replace(/ \(\d+\)$/, "") ?? String(v))
  return <Popover>
    <PopoverTrigger aria-label={`${label}: ${picked.join(", ") || "Any"}`}
      className={cn("flex h-9 min-w-0 items-center justify-between gap-2 rounded-md border border-input bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring", className)}>
      <span className="truncate">{picked.length > 2 ? `${picked.length} picked` : picked.join(", ") || "Any"}</span><ChevronDown className="size-4 shrink-0" aria-hidden /></PopoverTrigger>
    <PopoverContent align="start" className="max-h-80 w-64 overflow-y-auto bg-card p-2">
      {value.length ? <button className="mb-1 w-full rounded px-2 py-1.5 text-left text-sm font-semibold text-primary hover:bg-secondary" onClick={() => onChange([])}>Clear picks</button> : null}
      {groups.filter((g) => g.options.length).map((g, i) => <div key={i} role="group" aria-label={g.name ?? label}>
        {g.name ? <p className="px-2 pb-1 pt-2 text-xs text-muted-foreground">{g.name}</p> : null}
        {g.options.map((o) => <label key={String(o.value)} className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 text-sm hover:bg-secondary">
          <Checkbox checked={value.includes(o.value)} onCheckedChange={(on) => onChange(on === true ? [...value, o.value] : value.filter((v) => v !== o.value))} />{o.text}</label>)}
      </div>)}
    </PopoverContent>
  </Popover>
}

/** A rand amount that is saved when you leave the box or press Enter. */
export function Amount({ value, onSave, label, className, ...props }:
  { value: number | null | undefined; onSave: (v: number | null) => void; label?: string; className?: string; placeholder?: string; step?: number; id?: string }) {
  const [draft, setDraft] = useState<string | null>(null)
  const save = () => {
    if (draft === null) return
    const next = draft === "" ? null : Math.max(0, Math.round(Number(draft)))
    setDraft(null)
    if (next !== (value ?? null)) onSave(next)
  }
  return <Input type="number" min={0} aria-label={label} className={cn("bg-card", className)} value={draft ?? value ?? ""}
    onChange={(e) => setDraft(e.target.value)} onBlur={save} onKeyDown={(e) => e.key === "Enter" && save()} {...props} />
}

const LEVELS = { problem: ["Problem: ", "text-bad"], check: ["Check: ", "text-warn"], ok: ["Fits: ", "text-good"], todo: ["", ""] }
export function Notes({ notes }: { notes: Note[] }) {
  const order = ["problem", "todo", "check", "ok"]
  return <ul className="space-y-1.5 text-sm">{[...notes].sort((a, b) => order.indexOf(a.level) - order.indexOf(b.level)).map((n, i) =>
    <li key={i} className={LEVELS[n.level][1]}>{n.text.startsWith("Check") ? "" : LEVELS[n.level][0]}{n.text}</li>)}</ul>
}
