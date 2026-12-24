import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Amount, MultiPick, Notes, PartLink, Pick } from "@/components/shared"
import { plural, rand, type Change, type Data, type Wants } from "@/lib/parts"

const PLAN = ["CPU", "Motherboard", "Memory", "GPU", "Storage", "Power supply", "Case", "Cooling"]
// what "Clear" resets for each part, besides its maximum price. CPU and motherboard share the socket.
const OWN: Record<string, (keyof Wants)[]> = {
  CPU: ["socket"], Motherboard: ["socket"], Memory: ["ddr", "ram_gb", "ram_speed"], GPU: ["gpu"], Storage: ["storage_kind", "storage_gb"],
}
const ONE_DDR: Record<string, number> = { AM4: 4, AM5: 5, LGA1851: 5, LGA1200: 4 }

export function Dashboard({ data, change, want, seeAll }:
  { data: Data; change: Change; want: (w: Partial<Wants>) => void; seeAll: (type: string) => void }) {
  const { listings, wants, build, options } = data
  const count = (type: string, key: string, v: string) => listings.filter((r) => r.type === type && r.spec[key] === v).length
  const cards = options.gpus.map((g) => ({ g, n: count("GPU", "model", g) }))
  const picks = listings.filter((r) => data.picks.includes(r.key))
  const sum = build.total + picks.reduce((a, r) => a + (r.price ?? 0), 0)
  const gap = build.budget === null ? null : build.budget - sum
  const fixed = ONE_DDR[wants.socket ?? ""]

  const wantedCards = [wants.gpu ?? []].flat()
  const pickCards = (now: string[]) => {
    const none = now.includes("none") && !wantedCards.includes("none") // "None" and real cards rule each other out
    want({ gpu: none ? ["none"] : now.filter((c) => c !== "none") })
  }
  const text = (key: "socket" | "storage_kind") => ({ value: wants[key] ?? "", onChange: (e: { target: { value: string } }) => want({ [key]: e.target.value || undefined }) })
  const number = (key: "ddr" | "ram_gb" | "ram_speed" | "storage_gb") => ({ value: wants[key] ?? "", onChange: (e: { target: { value: string } }) => want({ [key]: Number(e.target.value) || undefined }) })
  const field = "grid gap-1 text-xs text-muted-foreground"
  const least = (values: number[], unit: string) => values.map((v) => <option key={v} value={v}>{v} {unit}</option>)

  return <section aria-label="Dashboard" className="space-y-3">
    <Card className="p-4 shadow-none">
      <h2 className="mb-3 text-lg font-semibold tracking-tight">What I want</h2>
      <div className="grid grid-cols-[repeat(auto-fill,minmax(180px,1fr))] gap-3">
        <label className={field}>Total budget (R)<Amount value={build.budget} step={500} placeholder="No limit" className="text-foreground" onSave={(budget) => change({ budget })} /></label>
        <label className={field}>CPU socket<Pick {...text("socket")}><option value="">Any</option>
          {options.sockets.map((s) => <option key={s} value={s}>{s} ({plural(count("CPU", "socket", s), "CPU")})</option>)}</Pick></label>
        <div className={field}>Graphics cards<MultiPick label="Graphics cards" value={wantedCards} onChange={pickCards} groups={[
          { options: [{ value: "none", text: "None, use built-in graphics" }, ...options.brands.map((b) => ({ value: b, text: `Any ${b} (${count("GPU", "brand", b)})` }))] },
          { name: "For sale now", options: cards.filter((c) => c.n).map((c) => ({ value: c.g, text: `${c.g} (${c.n})` })) },
          { name: "None for sale now", options: cards.filter((c) => !c.n).map((c) => ({ value: c.g, text: c.g })) }]} /></div>
        <label className={field}>Memory type<Pick {...number("ddr")}><option value="">Any that fits the socket</option><option value="5">DDR5</option><option value="4">DDR4</option><option value="3">DDR3</option></Pick></label>
        <label className={field}>Memory size, at least<Pick {...number("ram_gb")}><option value="">Any</option>{least([8, 16, 32, 64], "GB")}</Pick></label>
        <label className={field}>Memory speed, at least<Pick {...number("ram_speed")}><option value="">Any</option>{least([2666, 3000, 3200, 3600, 5200, 5600, 6000], "MHz")}</Pick></label>
        <label className={field}>Drive type<Pick {...text("storage_kind")}><option value="">Any</option><option value="SSD">Any SSD</option><option value="NVMe SSD">NVMe SSD</option></Pick></label>
        <label className={field}>Drive size, at least<Pick {...number("storage_gb")}><option value="">Any</option><option value="240">240 GB</option><option value="480">480 GB</option><option value="960">1 TB</option><option value="1900">2 TB</option></Pick></label>
      </div>
      {fixed && wants.ddr && fixed !== wants.ddr ? <p role="status" className="mt-3 text-sm text-warn">{wants.socket} motherboards use DDR{fixed}, so nothing will match with DDR{wants.ddr}.</p> : null}
      <Button variant="outline" size="sm" className="mt-4" onClick={async () => { if (await change({ budget: null })) await change({ wants: {} }) }}>Clear what I want</Button>
    </Card>

    <h2 className="pt-2 text-lg font-semibold tracking-tight">Cheapest parts that match</h2>
    {PLAN.map((type) => {
      const rows = listings.filter((r) => r.type === type)
      const yes = rows.filter((r) => r.meets === "yes").length, ask = rows.filter((r) => r.meets === "check").length
      const mine = build.parts.filter((p) => p.type === type), pick = picks.find((r) => r.type === type)
      const none = type === "GPU" && wantedCards.includes("none")
      const own = OWN[type] ?? [], anySet = wants.max?.[type] != null || own.some((k) => wants[k] !== undefined)
      const clear = () => want({ ...Object.fromEntries(own.map((k) => [k, undefined])), max: { ...wants.max, [type]: null } })
      const known = mine.map((p) => p.paid ?? p.now).filter((x) => x !== null)
      return <Card key={type} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 p-3.5 shadow-none lg:grid-cols-[120px_minmax(0,1fr)_auto_200px]">
        <div><h3 className="font-semibold">{type}</h3>
          <p className="text-sm text-muted-foreground">{none ? "Not needed" : plural(yes, "match", "matches")}</p>
          {ask && !none ? <p className="text-sm text-warn">{ask} to check</p> : null}</div>
        <div className="col-span-2 row-start-2 min-w-0 lg:col-span-1 lg:row-start-auto">
          {mine.length ? <><p className="text-sm text-good">In my build</p>{mine.map((p) => <p key={p.key}><PartLink row={p} /></p>)}
            <p className="text-lg font-bold tabular-nums">{known.length ? rand(known.reduce((a, b) => a + b, 0)) : "No price"}</p></>
            : pick ? <><PartLink row={pick} /><p className="text-lg font-bold tabular-nums">{rand(pick.price ?? 0)}</p></>
              : none ? null : type === "Cooling" ? <p className="text-sm text-muted-foreground">Optional if the CPU comes with a cooler</p>
                : <p className="text-sm text-warn">{yes ? "None of these fit with the other parts" : ask ? "Only posts you need to check" : "Nothing listed matches"}</p>}
        </div>
        <label className="flex items-center gap-2 text-sm text-muted-foreground">Max R
          <Amount label={`Maximum price for ${type}`} step={100} placeholder="No limit" className="w-24 text-foreground" value={wants.max?.[type]}
            onSave={(v) => want({ max: { ...wants.max, [type]: v } })} /></label>
        <div className="col-span-2 flex justify-end gap-2 lg:col-span-1">
          {pick && !mine.length ? <Button size="sm" aria-label={`Add ${pick.item}`} onClick={() => change({ add: pick.key })}>Add</Button> : null}
          {none ? null : <Button size="sm" variant="outline" aria-label={`See all matches for ${type}`} onClick={() => seeAll(type)}>See all</Button>}
          <Button size="sm" variant="outline" disabled={!anySet} aria-label={`Clear what I want for ${type}`} onClick={clear}>Clear</Button>
        </div>
      </Card>
    })}

    <Card className="space-y-3 p-4 shadow-none">
      <div aria-live="polite"><p className="text-xl font-bold tabular-nums">{build.parts.length ? "My build plus these parts: " : "These parts together: "}{rand(sum)}</p>
        {gap === null ? null : <p className={gap < 0 ? "text-bad" : "text-good"}>{gap < 0 ? `${rand(-gap)} over budget` : `${rand(gap)} left in the budget`}</p>}</div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <Button disabled={!picks.length} onClick={async () => { for (const r of picks) if (!(await change({ add: r.key }))) break }}>Add this set to my build</Button>
        <p className="flex-1 basis-64 text-sm text-muted-foreground">Cheapest is not always best value. Set limits above, or browse the matches and pick your own.</p>
      </div>
      <Notes notes={data.notes} />
    </Card>
  </section>
}
