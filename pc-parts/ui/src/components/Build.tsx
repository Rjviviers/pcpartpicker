import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Amount, Notes, PartLink } from "@/components/shared"
import { plural, rand, safeLink, type Change, type Data } from "@/lib/parts"

export function Build({ data, change }: { data: Data; change: Change }) {
  const { build } = data, order = Object.keys(data.updated)
  const parts = [...build.parts].sort((a, b) => order.indexOf(a.type) - order.indexOf(b.type))
  const [copied, setCopied] = useState("")
  const copy = async () => {
    const lines = parts.map((p) => {
      const price = p.paid ?? p.now
      return [`${p.type}: ${p.item} - ${price === null ? "ask the seller" : rand(price)}`, safeLink(p)].filter(Boolean).join("\n")
    })
    try {
      await navigator.clipboard.writeText(`PC build\n\n${lines.join("\n\n")}\n\nTotal: ${rand(build.total)}, without delivery`)
      setCopied("Copied. Paste it into a message.")
    } catch { setCopied("Your browser blocked copying. Use Save share page instead.") }
  }
  return <section aria-label="My build" className="space-y-3">
    <Card className="p-4 shadow-none">
      <div className="mb-2 flex items-center justify-between"><h2 className="text-lg font-semibold tracking-tight">My build</h2>
        {parts.length ? <Button variant="outline" size="sm" onClick={() => change({ clear: true })}>Clear build</Button> : null}</div>
      {parts.length ? <ul className="divide-y">{parts.map((p) => <li key={p.key} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-3">
        <div className="min-w-0 flex-1 basis-64"><p className="text-xs text-muted-foreground">{p.type}</p><PartLink row={p} />
          {!p.listed ? <p className="text-sm text-bad">No longer in the list. It may be sold, or posted 5 months ago or more.</p>
            : p.paid !== null && p.paid !== p.now ? <p className="text-sm text-muted-foreground">{p.now === null ? "Your price" : `Your price. Listed at ${rand(p.now)}.`}</p> : null}</div>
        <label className="flex items-center gap-2 text-sm">R<Amount className="w-28" label={`Price for ${p.item}`} placeholder="Enter price" value={p.paid ?? p.now} onSave={(value) => change({ price: p.key, value })} /></label>
        <Button variant="outline" size="sm" aria-label={`Remove ${p.item}`} onClick={() => change({ remove: p.key })}>Remove</Button>
      </li>)}</ul> : <p className="text-muted-foreground">Add parts from the dashboard or the list to see the total and check that they fit.</p>}
      {parts.length ? <p className="mt-3 text-sm text-muted-foreground">{build.unpriced ? `${plural(build.unpriced, "part has", "parts have")} no price yet. ` : ""}Delivery is not included.</p> : null}
    </Card>
    {parts.length ? <Card className="space-y-3 p-4 shadow-none">
      <h2 className="text-lg font-semibold tracking-tight">Share this build</h2>
      <p className="text-sm text-muted-foreground">Every part with its price and a link to its advert. Your budget isn't included. The page is a file you can send, and it keeps the build as it is now.</p>
      <div className="flex flex-wrap items-center gap-2">
        <Button asChild><a href="/api/share" download="pc-build.html">Save share page</a></Button>
        <Button asChild variant="outline"><a href="/api/share" target="_blank" rel="noopener">Preview</a></Button>
        <Button variant="outline" onClick={copy}>Copy as text</Button>
        <span role="status" className="text-sm text-muted-foreground">{copied}</span>
      </div>
    </Card> : null}
    {build.checks.length ? <Card className="p-4 shadow-none"><h2 className="mb-3 text-lg font-semibold tracking-tight">Will it fit together?</h2><Notes notes={build.checks} /></Card> : null}
  </section>
}
