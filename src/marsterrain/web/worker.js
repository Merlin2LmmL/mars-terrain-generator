// Runs the generator in the browser. Only used on the public web page, "mars-terrain ui" works with the local server.
import { loadPyodide } from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs'

const ready = (async () => {
  const python = await loadPyodide()
  await python.loadPackage(['numpy', 'scipy', 'pillow'])
  python.unpackArchive(await (await fetch('marsterrain.zip')).arrayBuffer(), 'zip', { extractDir: '/home/pyodide' })
  python.runPython(`
import json, sys
sys.path.insert(0, '/home/pyodide')
from marsterrain import app, net
engine = app.App('/tmp/out', 'mars')

def call(name, args):
    try:
        result = getattr(engine, name)(*json.loads(args))
    except net.Wanted as e:
        result = dict(wanted=e.parts)
    except (ValueError, TypeError, KeyError, MemoryError, OSError) as e:
        result = dict(error=str(e) or 'not enough memory')
    return result if isinstance(result, bytes) else json.dumps(result)

def keep(parts, data):
    for part, d in zip(json.loads(parts), data):
        net.store[tuple(part)] = None if d is None else d.to_py().tobytes()
`)
  return { call: python.globals.get('call'), keep: python.globals.get('keep'), python }
})()

// Further workers of the same kind compute pieces of a terrain and tiles of the landscape at the same time
const HELPER = location.search === '?helper', crew = [], lands = new Map()
function helper() {
  const h = { worker: new Worker('worker.js?helper', { type: 'module' }), waiting: new Map(), count: 0, open: new Map() }
  h.worker.onmessage = async ({ data }) => {
    if (data.ready) { crew.push(h); (await ready).python.runPython(`net.helpers = ${crew.length}`); return }
    const [done, failed] = h.waiting.get(data.id)
    h.waiting.delete(data.id)
    data.result?.error ? failed(Error(data.result.error)) : done(data.result)
  }
  h.ask = (name, args) => new Promise((done, failed) => { h.waiting.set(++h.count, [done, failed]); h.worker.postMessage({ id: h.count, name, args }) })
}
const idle = () => crew.reduce((a, b) => b.waiting.size < a.waiting.size ? b : a)
async function tile(args) {
  const h = idle(), key = args[0]
  if (!h.open.has(key)) h.open.set(key, h.ask('landscape', lands.get(key)))
  await h.open.get(key)
  return h.ask('tile', args)
}
ready.then(() => {
  if (HELPER) return postMessage({ ready: true })
  const count = navigator.deviceMemory < 4 ? 0 : Math.min(3, Math.floor((navigator.hardwareConcurrency || 2) / 2) - 1)
  for (let i = 0; i < count; i++) helper()
})

// The bucket has several names and a browser opens only six connections to each
const BUCKET = 'https://asc-pds-services.s3.us-west-2.amazonaws.com/', NAMES = [BUCKET, 'https://asc-pds-services.s3.amazonaws.com/', 'https://asc-pds-services.s3.dualstack.us-west-2.amazonaws.com/',
  'https://s3.us-west-2.amazonaws.com/asc-pds-services/', 'https://s3.dualstack.us-west-2.amazonaws.com/asc-pds-services/']
let turn = 0
const under = new Map()         // downloads that are under way, neighbouring tiles often want the same ones
function part(p) {
  const key = p.join()
  if (!under.has(key)) under.set(key, download(p).finally(() => under.delete(key)))
  return under.get(key)
}
async function download([url, start, end], tries = 4) {
  if (url.startsWith('compute:')) return idle().ask(url.slice(8), JSON.parse(start))
  if (url.startsWith(BUCKET)) url = NAMES[turn++ % NAMES.length] + url.slice(BUCKET.length)
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(url, start === null ? {} : { headers: { Range: `bytes=${start}-${end - 1}` } })
      if (r.status === 403 || r.status === 404) return      // Python gets None
      if (!r.ok) throw Error(r.status)
      return await r.arrayBuffer()
    } catch (e) { if (i === tries) throw e }
    await new Promise(done => setTimeout(done, 500 * i))
  }
}

async function run(name, args) {
  const { call, keep } = await ready
  for (;;) {
    const result = call(name, JSON.stringify(args))
    if (typeof result !== 'string') {
      const bytes = result.toJs()
      result.destroy()
      return bytes
    }
    const data = JSON.parse(result)
    if (!data?.wanted) return data
    keep(JSON.stringify(data.wanted), await Promise.all(data.wanted.map(p => part(p))))
  }
}

onmessage = async ({ data: { id, name, args } }) => {
  try {
    const result = name === 'tile' && crew.length ? await tile(args) : await run(name, args)
    if (name === 'landscape' && !result.error) lands.set(result.id, args)
    postMessage({ id, result }, result instanceof Uint8Array ? [result.buffer] : [])
  } catch (e) {
    postMessage({ id, result: { error: String(e).split('\n').at(-2) || String(e) } })
  }
}