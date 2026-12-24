import { useCallback, useEffect, useState } from "react"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import { Browse } from "@/components/Browse"
import { Build } from "@/components/Build"
import { Dashboard } from "@/components/Dashboard"
import { ICONS } from "@/components/shared"
import { cn } from "@/lib/utils"
import { plural, rand, type Chosen, type Data, type Status, type Wants } from "@/lib/parts"

const STOPPED = "The app has stopped. Start it again, then reload this page."
const VIEWS = [["dash", "Dashboard"], ["list", "Browse parts"], ["build", "My build"]] as const
type View = (typeof VIEWS)[number][0]
const post = (path: string, body: object) => fetch(path, { method: "POST", headers: { "X-Parts-List": "1" }, body: JSON.stringify(body) })

export default function App() {
  const [data, setData] = useState<Data | null>(null), [status, setStatus] = useState<Status | null>(null)
  const [error, setError] = useState(""), [view, setView] = useState<View>("dash"), [type, setType] = useState("")
  const [wanted, setWanted] = useState(false), [chosen, setChosen] = useState<Record<string, Chosen>>({})

  const load = useCallback(async () => {
    const d: Data = await (await fetch("/api/listings")).json()
    if (!d.options) throw new Error("The app was updated. Close its black window, start it again, then reload this page.")
    setData(d); setStatus(d.status)
    return d
  }, [])
  useEffect(() => { load().then((d) => setWanted(Object.keys(d.wants).length > 0)).catch((e) => setError(e.message.startsWith("The app was") ? e.message : STOPPED)) }, [load])

  const running = status?.running
  useEffect(() => {
    if (!running) return
    let done = -1, stop = false
    const timer = setInterval(async () => {
      try {
        const s: Status = await (await fetch("/api/status")).json()
        if (stop) return
        setStatus(s)
        if (s.done !== done || !s.running) { done = s.done; await load() }
      } catch { if (!stop) { setError(STOPPED); setStatus(null) } }
    }, 1500)
    return () => { stop = true; clearInterval(timer) }
  }, [running, load])

  const change = async (body: object) => {
    const res = await post("/api/build", body).catch(() => null)
    if (!res) { setError(STOPPED); return false }
    const d = await res.json()
    if (!res.ok) { setError(d.error); return false }
    setError(""); setData(d)
    if ("wants" in body) setWanted(Object.keys(d.wants).length > 0)
    return true
  }
  const go = (v: View) => { setView(v); window.scrollTo(0, 0) }
  const refresh = async () => {
    try { await post("/api/refresh", { type: view === "list" && type ? type : null }); await load() } catch { setError(STOPPED) }
  }
  if (!data) return <main className="p-6"><p role="status">{error || "Loading the list."}</p></main>

  const { build } = data
  const checked = Object.values(data.updated).filter((x) => x !== null).sort()[0]
  const gap = build.budget === null ? null : build.budget - build.total
  const problems = build.checks.filter((c) => c.level === "problem").length, asks = build.checks.filter((c) => c.level === "check").length
  return <div className="pb-24 text-[15px]">
    <header className="border-b bg-card"><div className="mx-auto flex max-w-[1480px] flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
      <h1 className="text-lg font-bold tracking-tight">Second-hand PC builder</h1>
      <nav aria-label="View" className="flex gap-1">{VIEWS.map(([v, name]) => <Button key={v} variant="ghost" aria-current={view === v ? "page" : undefined}
        className={cn("px-3", view === v ? "bg-secondary text-primary hover:text-primary" : "text-muted-foreground")} onClick={() => go(v)}>{name}</Button>)}</nav>
      <Button variant="outline" className="ml-auto" disabled={running} onClick={refresh}>{running ? "Refreshing" : view === "list" && type ? `Refresh ${type}` : "Refresh all parts"}</Button>
    </div></header>

    <main className="mx-auto max-w-[1480px] px-4 py-3">
      <p className="text-sm text-muted-foreground">{checked ? `Last checked ${new Date(checked).toLocaleString()}` : "Not checked yet"}. Only posts less than 5 months old. Sold parts can stay listed until the seller closes the post.</p>
      {running && status ? <div role="status" className="mt-2 space-y-1 text-sm"><p>Checking {status.step || "Carbonite"}. {plural(status.pages, "page")} loaded, a few seconds apart.</p>
        <Progress aria-label="Refresh progress" value={(100 * status.done) / (status.total || 1)} /></div> : null}
      <div role="alert" className="text-sm text-warn">{error ? <p className="mt-2">{error}</p> : null}
        {status?.errors.length ? <p className="mt-2">Some sections could not be updated, so their older listings are still shown: {status.errors.join("; ")}</p> : null}</div>

      <div className="mt-3 grid items-start gap-4 lg:grid-cols-[270px_minmax(0,1fr)]">
        <nav aria-label="Part type" className="flex min-w-0 gap-2 overflow-x-auto p-0.5 pb-2 lg:grid">
          {["", ...Object.keys(data.updated)].map((k) => {
            const Icon = ICONS[k] ?? ICONS[""], mine = build.parts.filter((p) => p.type === k), on = view === "list" && type === k
            return <button key={k} aria-current={on ? "true" : undefined} onClick={() => { setType(k); go("list") }}
              className={cn("flex min-w-0 shrink-0 items-center gap-3 rounded-md border bg-secondary p-2.5 text-left hover:border-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring lg:p-3", on && "border-primary ring-1 ring-primary")}>
              <Icon className={cn("size-6 shrink-0 lg:size-9", on ? "text-primary" : "text-muted-foreground")} strokeWidth={1.25} aria-hidden />
              <span className="min-w-0 max-w-36 lg:max-w-none"><span className="block font-semibold tracking-tight">{k || "All parts"}</span>
                {mine.length ? <span className="block truncate text-sm text-good">{mine.map((p) => p.item).join(", ")}</span>
                  : <span className="block text-sm text-muted-foreground">{data.listings.filter((r) => !k || r.type === k).length} for sale</span>}</span>
            </button>
          })}
        </nav>
        {view === "dash" ? <Dashboard data={data} change={change} want={(w: Partial<Wants>) => change({ wants: { ...data.wants, ...w } })}
          seeAll={(k) => { setType(k); setChosen({ ...chosen, [k]: {} }); setWanted(true); go("list") }} />
          : view === "list" ? <Browse key={type} data={data} type={type} wanted={wanted} setWanted={setWanted} chosen={chosen[type] ?? {}}
            setChosen={(c) => setChosen({ ...chosen, [type]: c })} change={change} />
            : <Build data={data} change={change} />}
      </div>
    </main>

    <div role="region" aria-label="Build total" className="fixed inset-x-0 bottom-0 border-t bg-secondary"><div className="mx-auto flex max-w-[1480px] flex-wrap items-center gap-x-5 gap-y-1 px-4 py-3">
      <span className="text-sm text-muted-foreground">My build</span><span aria-live="polite" className="text-2xl font-bold tabular-nums">{rand(build.total)}</span>
      {gap === null ? null : <span className={gap < 0 ? "text-bad" : "text-good"}>{gap < 0 ? `${rand(-gap)} over budget` : `${rand(gap)} left of ${rand(build.budget ?? 0)}`}</span>}
      {problems ? <span className="text-bad">{plural(problems, "problem")}</span> : asks ? <span className="text-warn">{asks} to check</span> : null}
      <Button className="ml-auto" onClick={() => go("build")}>See my build</Button>
    </div></div>
  </div>
}
