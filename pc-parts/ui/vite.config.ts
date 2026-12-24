import { spawn, spawnSync, type ChildProcess } from "node:child_process"
import { watch } from "node:fs"
import path from "node:path"
import react from "@vitejs/plugin-react"
import { defineConfig, type Plugin } from "vite"

const APP = path.resolve(import.meta.dirname, "..")
const PORT = "8766" // next to the normal app's 8765, so both can run

/** `npm run dev`: run app.py for the data, and restart it when a .py file is saved. */
function pythonApp(): Plugin {
  return {
    name: "python-app",
    apply: "serve",
    configureServer(server) {
      const py = spawnSync("py", ["-3", "-c", ""]).status === 0 ? ["py", "-3"] : ["python"]
      let child: ChildProcess | undefined, timer: NodeJS.Timeout | undefined
      const start = () => {
        child = spawn(py[0], [...py.slice(1), "app.py", "--no-browser"],
          { cwd: APP, stdio: "inherit", env: { ...process.env, PC_PARTS_PORT: PORT } })
        child.on("error", (e) => server.config.logger.error(`Could not start Python: ${e.message}`))
      }
      const stop = () => {
        // "py" starts python as its own child, so stop both
        if (child?.pid && child.exitCode === null) {
          if (process.platform === "win32") spawnSync("taskkill", ["/pid", String(child.pid), "/t", "/f"])
          else child.kill()
        }
      }
      start()
      const watcher = watch(APP, (_, file) => {
        if (!file?.endsWith(".py")) return
        clearTimeout(timer)
        timer = setTimeout(() => {
          stop()
          start()
          setTimeout(() => server.ws.send({ type: "full-reload" }), 1000)
        }, 200)
      })
      server.httpServer?.on("close", () => { watcher.close(); stop() })
      process.on("exit", stop)
    },
  }
}

/** `npm run build`: put the script and styles inside index.html, so the app needs only Python. */
function oneFile(): Plugin {
  return {
    name: "one-file",
    apply: "build",
    enforce: "post",
    generateBundle(_, bundle) {
      const page = bundle["index.html"]
      if (page?.type !== "asset") return
      let html = String(page.source)
      for (const [name, f] of Object.entries(bundle)) {
        const tag = new RegExp(`<(script|link)[^>]*${path.basename(name).replace(/\./g, "\\.")}"[^>]*>(</script>)?`)
        if (f.type === "chunk") html = html.replace(tag, () => `<script type="module">${f.code.replace(/<\/script/g, "<\\/script")}</script>`)
        else if (name.endsWith(".css")) html = html.replace(tag, () => `<style>${f.source}</style>`)
        else continue
        delete bundle[name]
      }
      page.source = html
    },
  }
}

export default defineConfig({
  plugins: [react(), pythonApp(), oneFile()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  server: { port: 5173, strictPort: true, proxy: { "/api": { target: `http://127.0.0.1:${PORT}`, changeOrigin: true } } },
  build: { outDir: APP, emptyOutDir: false },
})
