import { useState } from "react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { ICONS, MultiPick, PartLink, Pick } from "@/components/shared"
import { FACETS, day, facts, isReseller, passes, plural, rand, sortValues, titleAddsInfo, values,
  type Change, type Chosen, type Data, type Row } from "@/lib/parts"

export function Browse({ data, type, wanted, setWanted, chosen, setChosen, change }:
  { data: Data; type: string; wanted: boolean; setWanted: (v: boolean) => void; chosen: Chosen; setChosen: (c: Chosen) => void; change: Change }) {
  const [q, setQ] = useState(""), [max, setMax] = useState(""), [sort, setSort] = useState("cheap")
  const [priced, setPriced] = useState(false), [noShops, setNoShops] = useState(false), [fits, setFits] = useState(false)
  const words = q.toLowerCase().split(/\s+/).filter(Boolean), limit = Number(max) || Infinity
  const ofType = data.listings.filter((r) => !type || r.type === type)
  const rows = ofType.filter((r) => (r.price === null ? !priced && limit === Infinity : r.price <= limit)
    && !(noShops && isReseller(r)) && !(fits && r.clash.length) && !(wanted && r.meets === "no") && (!type || passes(r, chosen))
    && words.every((w) => `${r.item} ${r.title} ${r.condition} ${r.location}`.toLowerCase().includes(w)))
    .sort(sort === "new" ? (a, b) => b.posted.localeCompare(a.posted) : (a, b) => (a.price ?? 1e12) - (b.price ?? 1e12))
  const anySet = !!(q || max || priced || noShops || fits || wanted || Object.values(chosen).some(Boolean))
  const clear = () => { setQ(""); setMax(""); setPriced(false); setNoShops(false); setFits(false); setWanted(false); setChosen({}) }
  const tick = (label: string, on: boolean, set: (v: boolean) => void) =>
    <label className="flex cursor-pointer items-center gap-2 text-sm"><Checkbox checked={on} onCheckedChange={(v) => set(v === true)} />{label}</label>

  return <section aria-label="Parts for sale" className="space-y-3">
    <Card className="space-y-3 p-4 shadow-none">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-lg font-semibold tracking-tight">{type || "All parts"}</h2>
        <Badge variant="secondary" role="status">{plural(rows.length, "listing")}</Badge>
        <Input type="search" aria-label="Search" placeholder="Search, for example 3060 or am4" className="min-w-0 flex-1 basis-48 bg-card" value={q} onChange={(e) => setQ(e.target.value)} />
        <label className="flex items-center gap-2 text-sm">Max R<Input type="number" min={0} step={100} className="w-24 bg-card" value={max} onChange={(e) => setMax(e.target.value)} /></label>
        <Pick aria-label="Sort" value={sort} onChange={(e) => setSort(e.target.value)}><option value="cheap">Cheapest first</option><option value="new">Newest first</option></Pick>
      </div>
      {type && FACETS[type] ? <div role="group" aria-label={`Filters for ${type}`} className="flex flex-wrap items-end gap-3 border-t pt-3">
        {FACETS[type].map(({ key, name, show = String, least, many }) => {
          const found = sortValues(key, [...new Set(ofType.flatMap((r) => values(r, key)))])
          const unknown = ofType.filter((r) => !values(r, key).length).length
          if (many) return <div key={key} className="grid gap-1 text-xs text-muted-foreground">{name}
            <MultiPick label={name} className="w-48" value={chosen[key] ? JSON.parse(chosen[key]) as (string | null)[] : []}
              onChange={(v) => setChosen({ ...chosen, [key]: v.length ? JSON.stringify(v) : "" })}
              groups={[{ options: [...found.map((v) => ({ value: String(v) as string | null, text: `${show(v)} (${ofType.filter((r) => values(r, key).includes(v)).length})` })),
                ...(unknown ? [{ value: null, text: `Not stated (${unknown})` }] : [])] }]} /></div>
          return <label key={key} className="grid gap-1 text-xs text-muted-foreground">{name}{least ? ", at least" : ""}
            <Pick className="max-w-56" value={chosen[key] ?? ""} onChange={(e) => setChosen({ ...chosen, [key]: e.target.value })}>
              <option value="">Any</option>
              {found.map((v) => <option key={String(v)} value={JSON.stringify(v)}>{show(v)} ({ofType.filter((r) => values(r, key).some((x) => (least ? x >= v : x === v))).length})</option>)}
              {unknown || chosen[key] === "null" ? <option value="null">Not stated ({unknown})</option> : null}
              {chosen[key] && chosen[key] !== "null" && !found.some((v) => JSON.stringify(v) === chosen[key]) ? <option value={chosen[key]}>{show(JSON.parse(chosen[key]))} (0)</option> : null}
            </Pick></label>
        })}
      </div> : type ? null : <p className="border-t pt-3 text-sm text-muted-foreground">Pick a part type to filter by socket, speed, size and more.</p>}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t pt-3">
        {tick("Only what I want", wanted, setWanted)}{tick("Only with a price", priced, setPriced)}
        {tick("Hide resellers", noShops, setNoShops)}{tick("Hide parts that clash with my build", fits, setFits)}
        <Button variant="outline" size="sm" className="ml-auto" disabled={!anySet} onClick={clear}>Clear {type || "all"} filters</Button>
      </div>
    </Card>
    {rows.map((r) => <PartCard key={r.key + r.price} row={r} showType={!type} wanted={wanted} added={data.build.parts.some((p) => p.key === r.key)} change={change} />)}
    {rows.length ? null : <Card className="p-4 shadow-none">{data.listings.length ? "No listings match. Try fewer filters or a higher price." : "No listings yet. Press Refresh to load them from Carbonite."}</Card>}
  </section>
}

function PartCard({ row: r, showType, wanted, added, change }: { row: Row; showType: boolean; wanted: boolean; added: boolean; change: Change }) {
  const Icon = ICONS[r.type] ?? ICONS[""]
  const chips = [showType ? r.type : "", ...facts(r), isReseller(r) ? "Reseller" : ""].filter(Boolean)
  const about = [[r.condition, r.age && `Age: ${r.age}`], [r.location, day(r.posted), r.warranty && `Warranty: ${r.warranty}`]]
    .map((line) => line.filter(Boolean).join(" · ")).filter(Boolean)
  return <Card className="flex gap-4 p-3.5 shadow-none">
    <div className="hidden size-20 shrink-0 items-center justify-center rounded-md bg-secondary text-muted-foreground sm:flex"><Icon className="size-10" strokeWidth={1.25} aria-hidden /></div>
    <article className="min-w-0 flex-1 space-y-2">
      <PartLink row={r} />
      {titleAddsInfo(r) ? <p className="text-sm text-muted-foreground">Post: {r.title}</p> : null}
      {chips.length ? <ul className="flex flex-wrap gap-1.5">{chips.map((c) => <li key={c}><Badge variant="secondary">{c}</Badge></li>)}</ul> : null}
      {wanted && r.meets === "check" ? <p className="text-sm text-warn">Check: {r.why.join(" ")}</p> : null}
      {r.clash.length && !added ? <p className="text-sm text-bad">Clashes: {r.clash.join(" ")}</p> : null}
      {r.check || (r.price === null && r.price_text) ? <p className="text-sm text-warn">{r.check ? "Check the price: " : ""}{r.price_text}</p> : null}
      <div className="flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
        <div className="min-w-0 flex-1 basis-56 text-sm text-muted-foreground">{about.map((l) => <p key={l}>{l}</p>)}</div>
        <div className="ml-auto flex items-center gap-4"><span className="whitespace-nowrap text-xl font-bold tabular-nums">{r.price === null ? "See post" : rand(r.price)}</span>
          <Button variant="outline" disabled={added} aria-label={`${added ? "Added" : "Add"} ${r.item}`} onClick={() => change({ add: r.key })}>{added ? "Added" : "Add"}</Button></div>
      </div>
    </article>
  </Card>
}
