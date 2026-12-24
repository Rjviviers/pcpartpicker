import { useState, type SelectHTMLAttributes } from "react"
import { CircuitBoard, Cpu, Fan, Gpu, HardDrive, LayoutGrid, MemoryStick, Monitor, PcCase, Zap, type LucideIcon } from "lucide-react"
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
