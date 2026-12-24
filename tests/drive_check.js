// node tests/drive_check.js: the rover of the test drive on simple shapes
const { readFileSync } = require('fs'), assert = require('assert')
const createRover = new Function(readFileSync(__dirname + '/../src/marsterrain/web/physics.js', 'utf8') + '; return createRover')()

function on(shape, soft = () => false) {
  const step = 0.02, half = 6, n = 2 * half / step + 1, z = new Float64Array(n * n), last = i => Math.max(0, Math.min(n - 1, i))
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) z[i * n + j] = shape(j * step - half, i * step - half)
  const node = (i, j) => z[last(i) * n + last(j)]
  const height = (x, y) => {
    const u = (x + half) / step, v = (y + half) / step, j = Math.floor(u), i = Math.floor(v), a = u - j, b = v - i
    return (node(i, j) * (1 - a) + node(i, j + 1) * a) * (1 - b) + (node(i + 1, j) * (1 - a) + node(i + 1, j + 1) * a) * b
  }
  const r = createRover({ step, height, soft, grip: [0.6, 0.31] })
  r.put(0, 0, 0)
  r.run(1.5, 0, 0)
  return r
}
const log = (name, r) => console.log(name.padEnd(22), 'x', r.state.p[0].toFixed(2), 'y', r.state.p[1].toFixed(2), 'z', r.state.p[2].toFixed(3), 'lean', r.lean.toFixed(1))
const heading = r => Math.atan2(r.state.m[1], r.state.m[0])

let r = on(() => 0)
log('flat', r)
assert(Math.abs(r.state.p[2] - 0.079) < 0.008 && r.lean < 3)        // 0.079 m is the height of base_link at rest in Gazebo
r.run(4, 0.5, 0); log('4 s at 0.5 m/s', r)
assert(r.state.p[0] > 1.6 && r.state.p[0] < 2.05 && Math.abs(r.state.p[1]) < 0.05)
r.run(1, 0, 0)
let x = r.state.p[0]; r.run(2, 0, 0); assert(Math.abs(r.state.p[0] - x) < 0.01)
let a = heading(r); r.run(1, 0, 1); a = heading(r) - a; console.log('turned', a.toFixed(2)); assert(a > 0.6 && a < 1.3)

const stepAt = h => (x => x > 0.5 ? h : 0)
r = on(stepAt(0.04)); r.run(5, 0.5, 0); log('4 cm step', r); assert(r.state.p[0] > 1.2 && r.lean < 10)
r = on(stepAt(0.4)); r.run(5, 0.5, 0); log('40 cm wall', r); assert(r.state.p[0] < 0.6 && r.lean < 45)
r.run(3, -0.5, 0); log('back from the wall', r)
r = on(x => Math.max(0, x - 0.4) * Math.tan(20 * Math.PI / 180)); r.run(5, 0.5, 0); log('20 degree slope', r); assert(r.state.p[0] > 1 && Math.abs(r.lean - 20) < 10)
x = r.state.p[0]; r.run(4, 0, 0); assert(Math.abs(r.state.p[0] - x) < 0.15)
r = on((x, y) => y * Math.tan(55 * Math.PI / 180)); r.run(3, 0, 0); log('55 degrees sideways', r); assert(r.lean > 45 || Math.abs(r.state.p[1]) > 0.5)
r = on(x => x > 1 ? -1 : 0); r.run(4, 0.6, 0); log('over a 1 m cliff', r); assert(r.state.p[2] < -0.7 && r.state.p.every(Number.isFinite))
r.put(r.state.p[0], r.state.p[1], 0); r.run(1.5, 0, 0); log('back on its wheels', r); assert(r.lean < 5)
r = on(() => 0); r.run(30, 0.6, 0); log('beyond the edge', r); assert(r.state.p[0] > 10)
r = on(() => 0, () => true); r.run(4, 0.5, 0); log('soft sand', r)
const t = Date.now(); r.run(10, 0.5, 0.5); console.log('10 s take', Date.now() - t, 'ms')
