// Runs the generator in the browser. Only used on the public web page, "mars-terrain ui" works with the local server.
import { loadPyodide } from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs'

const ready = (async () => {
  const python = await loadPyodide()
  await python.loadPackage(['numpy', 'scipy', 'pillow'])
  python.unpackArchive(await (await fetch('marsterrain.zip')).arrayBuffer(), 'zip', { extractDir: '/home/pyodide' })
  python.runPython(`
import json, sys
sys.path.insert(0, '/home/pyodide')
from marsterrain import app, relief
relief.WORKERS = 1
engine = app.App('/tmp/out', 'mars')

def call(name, args):
    try:
        result = getattr(engine, name)(*json.loads(args))
    except (ValueError, TypeError, MemoryError, OSError) as e:
        result = dict(error=str(e) or 'not enough memory')
    return result if isinstance(result, bytes) else json.dumps(result)
`)
  return python.globals.get('call')
})()

onmessage = async ({ data: { id, name, args } }) => {
  try {
    const result = (await ready)(name, JSON.stringify(args))
    if (typeof result === 'string') return postMessage({ id, result: JSON.parse(result) })
    const bytes = result.toJs()
    result.destroy()
    postMessage({ id, result: bytes }, [bytes.buffer])
  } catch (e) {
    postMessage({ id, result: { error: String(e.message || e).trim().split('\n').pop() } })
  }
}
