// The land around the terrain, without end: square tiles from the generator, smaller and finer close to the camera and the rover
const landscape = (() => {
  const RADIUS = 3389500, LANES = 8, MOST = 1000, FINER = 1.7
  const group = new THREE.Group(), tiles = new Map(), eye = new THREE.Vector3(), shift = new THREE.Vector3(), box = new THREE.Box3(), view = new THREE.Frustum(), combined = new THREE.Matrix4()
  const loading = new Set()
  let about = null, busy = 0, round = 0, version = 0, floor = 0, wanted = [], shape = null, material = null, complete = false      // complete: everything in view has arrived once
  scene.add(group)
  group.visible = false

  // ---------- tiles ----------

  // All tiles share the same triangles. Each has a rim that hangs down and hides gaps to coarser neighbours.
  function triangles(cells) {
    const n = cells + 1, index = [], rim = [], edges = [k => k, k => cells * n + cells - k, k => (cells - k) * n, k => k * n + cells]
    for (let i = 0; i < cells; i++) for (let j = 0; j < cells; j++) { const a = i * n + j; index.push(a, a + 1, a + n, a + 1, a + n + 1, a + n) }
    edges.forEach((at, e) => { for (let k = 0; k < cells; k++) { const a = n * n + e * n + k; rim.push(a, a + 1, at(k), a + 1, at(k + 1), at(k)) } })
    const triangles = list => new THREE.BufferAttribute(new Uint16Array(list), 1)
    return { n, top: triangles(index), rim: triangles(rim), whole: triangles([...index, ...rim]), edge: edges.flatMap(at => Array.from({ length: n }, (_, k) => at(k))) }
  }
  function fill(t, data) {
    const { n, edge } = shape, count = n * n, [rocks, low, high] = new Float32Array(data, 0, 4), step = about.step * 2 ** t.level
    let at = 16
    const take = (Type, k) => { const a = new Type(data, at, k); at += a.byteLength; return a }
    const drawn = take(Float32Array, count), z = t.level ? drawn : take(Float32Array, count), normal = take(Int16Array, 4 * count), corners = take(Float32Array, 9 * rocks), paint = take(Uint8Array, 4 * count), stone = take(Uint8Array, 12 * rocks)
    const total = count + edge.length, position = new Float32Array(3 * total), normals = new Int16Array(4 * total), colours = new Uint8Array(4 * total)
    normals.set(normal)
    colours.set(paint)
    for (let i = 0; i < total; i++) {
      const from = i < count ? i : edge[i - count]
      position[3 * i] = from % n * step
      position[3 * i + 1] = Math.floor(from / n) * step
      position[3 * i + 2] = drawn[from] - (i < count ? 0 : 3 * step)
      if (i >= count) for (let c = 0; c < 4; c++) { normals[4 * i + c] = normal[4 * from + c]; colours[4 * i + c] = paint[4 * from + c] }
    }
    const attributes = { position: new THREE.BufferAttribute(position, 3), normal: new THREE.BufferAttribute(normals, 4, true), color: new THREE.BufferAttribute(colours, 4, true) }, lit = t.level < 3
    t.mesh = new THREE.Group()
    const add = (index, shadow) => {
      const g = new THREE.BufferGeometry()
      for (const name in attributes) g.setAttribute(name, attributes[name])
      const m = new THREE.Mesh(g.setIndex(index), material)
      m.castShadow = shadow
      t.mesh.add(m)
    }
    if (lit) { add(shape.top, true); add(shape.rim, false) }         // the shadow of the rim would be a line on the ground
    else add(shape.whole, false)
    if (rocks) {
      const r = new THREE.BufferGeometry()
      r.setAttribute('position', new THREE.BufferAttribute(corners, 3))
      r.setAttribute('color', new THREE.BufferAttribute(stone, 4, true))
      r.computeVertexNormals()
      const m = new THREE.Mesh(r, material)
      m.castShadow = lit
      t.mesh.add(m)
    }
    for (const m of t.mesh.children) { m.frustumCulled = false; m.receiveShadow = true }
    t.mesh.position.set(t.j * t.size, t.i * t.size, 0)
    Object.assign(t, { z, ground: paint, low, high })
    group.add(t.mesh)
    version++
  }
  function drop(key, t) {
    if (t.mesh) { group.remove(t.mesh); t.mesh.children.forEach(m => m.geometry.dispose()) }
    tiles.delete(key)
  }
  function load(t) {
    const mine = about
    t.asked = true
    loading.add(t)
    busy++
    engine.tile(mine.id, t.level, t.i, t.j).then(data => { if (mine === about) fill(t, data) }, () => { t.asked = 'failed' }).finally(() => { busy--; loading.delete(t); if (mine === about) draw() })
  }

  // ---------- which tiles are shown ----------

  // Height range of a tile that has not arrived, from the finest one above it that has
  function guess(t, above) {
    if (t.mesh || !above || t.from === above) return
    const N = about.cells, f = 2 ** (above.level - t.level), reach = k => [Math.max(0, Math.floor(k * N)), Math.min(N, Math.ceil((k + 1 / f) * N))], [i0, i1] = reach(t.i / f - above.i), [j0, j1] = reach(t.j / f - above.j)
    let low = Infinity, high = -Infinity
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const h = above.z[i * (N + 1) + j]; low = Math.min(low, h); high = Math.max(high, h) }
    Object.assign(t, { from: above, low: low - 0.05 * t.size, high: high + 0.05 * t.size })
  }

  // old: finer tiles that only stay until the one above them has arrived. extra: sharper than necessary, loaded last.
  function visit(level, i, j, above, old, extra) {
    const key = `${level}/${i}/${j}`, size = about.step * about.cells * 2 ** level, top = about.levels - 1
    let t = tiles.get(key)
    if (!t) tiles.set(key, t = { level, i, j, size, mesh: null, asked: false })
    guess(t, above)
    const x = j * size, y = i * size, low = t.low ?? floor, high = t.high ?? floor
    const gap = p => Math.hypot(Math.max(x - p.x, 0, p.x - x - size), Math.max(y - p.y, 0, p.y - y - size))
    const flat = gap(eye), aside = about.focus ? gap(about.focus) : Infinity, sunk = about.bend * flat * flat
    t.used = round
    t.parts = null
    t.shown = false
    t.hidden = about.bend && flat > Math.sqrt(Math.max(0, eye.z - floor) / about.bend) + Math.sqrt(Math.max(0, high - floor) / about.bend) + size     // below the horizon
    if (t.hidden) { t.covered = true; return t }
    const far = Math.min(Math.hypot(flat, Math.max(0, eye.z - high)), aside)
    box.min.set(x - about.x, y - about.y, low - about.low - about.bend * (flat + 1.5 * size) ** 2)
    box.max.set(x - about.x + size, y - about.y + size, high - about.low - sunk + 0.1 * size)
    t.inside = view.intersectsBox(box)
    const reach = size * (level < 4 ? 1.2 : 0.8), basic = level && far < reach, near = level && far < reach * (drive.active ? 1 : FINER), parts = [[0, 0], [0, 1], [1, 0], [1, 1]].map(([a, b]) => [2 * i + a, 2 * j + b])
    // Tiles between the coarsest and the ones in view are only needed around the camera, where they tell how high the ground is
    const needed = !basic || level === top || ((top - level) % 2 === 0 && Math.min(flat, aside) < 0.25 * size)
    if (!t.mesh && !t.asked && needed && !old) { t.weight = level === top ? Infinity : size / (far + 0.5 * about.step * about.cells) * (t.inside || basic ? 1 : 0.1) * (extra ? 0.05 : 1); wanted.push(t) }
    t.extra = extra
    t.close = far < 0.3 * size         // far too coarse here, haze looks better than a wrong wall
    const kept = !near && level && !t.mesh && parts.some(([a, b]) => tiles.get(`${level - 1}/${a}/${b}`)?.covered)
    if (near || kept) t.parts = parts.map(([a, b]) => visit(level - 1, a, b, t.mesh ? t : above, old || kept, extra || !basic))
    t.covered = !!t.mesh || !t.inside || !!t.parts?.every(p => p.covered)
    return t
  }
  function show(t) {
    if (t.hidden) return
    if (t.parts && (t.parts.every(p => p.covered) || !t.mesh || t.close)) return t.parts.forEach(show)
    t.shown = !!t.mesh && t.inside
  }
  function update() {
    if (!about) return
    round++
    camera.updateMatrixWorld()
    eye.copy(camera.position).add(shift.set(about.x, about.y, about.low))
    view.setFromProjectionMatrix(combined.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse))
    wanted = []
    const top = about.levels - 1, size = about.step * about.cells * 2 ** top, i = Math.floor(eye.y / size), j = Math.floor(eye.x / size), roots = []
    for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) roots.push(visit(top, i + a, j + b, null, false, false))
    const lows = roots.filter(t => t.mesh).map(t => t.low)
    if (lows.length) floor = Math.min(...lows)
    roots.forEach(show)
    for (const [key, t] of tiles) {
      if (t.mesh) t.mesh.visible = t.shown && t.used === round
      if (tiles.size > MOST && t.used < round - 200) drop(key, t)
    }
    wanted.sort((a, b) => b.weight - a.weight)
    const missing = [...wanted, ...loading].some(t => t.inside && !t.extra)
    if (!complete && !missing) { complete = true; surroundings.arrange() }
    while (busy < LANES && wanted.length) load(wanted.shift())
  }

  // ---------- heights for the rover and the LiDAR ----------

  // A regular grid of heights around a point with the spacing of a level, from the finest tiles that have arrived
  function patch(x, y, level, cells) {
    x += about.x
    y += about.y
    const step = about.step * 2 ** level, n = cells + 1, i0 = Math.round(y / step) - cells / 2, j0 = Math.round(x / step) - cells / 2, N = about.cells, z = new Float32Array(n * n), ground = level ? null : new Uint8Array(n * n)
    let whole = true
    for (let bi = Math.floor(i0 / N); bi * N < i0 + n; bi++) for (let bj = Math.floor(j0 / N); bj * N < j0 + n; bj++) {
      let t = null, k = 1
      for (let l = level; l < about.levels && !t?.mesh; l++, k *= 2) t = tiles.get(`${l}/${Math.floor(bi * N / (k * N))}/${Math.floor(bj * N / (k * N))}`)
      k /= 2
      if (!t?.mesh) { whole = false; continue }
      if (k > 1) whole = false
      for (let i = Math.max(i0, bi * N); i < Math.min(i0 + n, (bi + 1) * N); i++) for (let j = Math.max(j0, bj * N); j < Math.min(j0 + n, (bj + 1) * N); j++) {
        const v = i / k - t.i * N, u = j / k - t.j * N, r = Math.min(N - 1, Math.floor(v)), c = Math.min(N - 1, Math.floor(u)), a = u - c, b = v - r, o = r * (N + 1) + c, q = (i - i0) * n + j - j0
        z[q] = (t.z[o] * (1 - a) + t.z[o + 1] * a) * (1 - b) + (t.z[o + N + 1] * (1 - a) + t.z[o + N + 2] * a) * b - about.low
        if (ground) ground[q] = t.ground[4 * (Math.round(v) * (N + 1) + Math.round(u)) + 3]
      }
    }
    return { z, ground, n, step, x0: j0 * step - about.x, y0: i0 * step - about.y, whole }
  }

  function height(x, y) {
    x += about.x
    y += about.y
    for (let l = 0; l < about.levels; l++) {
      const size = about.step * about.cells * 2 ** l, t = tiles.get(`${l}/${Math.floor(y / size)}/${Math.floor(x / size)}`), k = about.cells / size
      if (t?.mesh) return t.z[Math.round(y * k - t.i * about.cells) * (about.cells + 1) + Math.round(x * k - t.j * about.cells)] - about.low
    }
    return -Infinity
  }
  // Heights between which nearly everything in view lies
  function range() {
    const seen = [], p = new THREE.Vector3(), N = about.cells
    for (const t of tiles.values()) if (t.shown) for (let i = 0; i <= N; i += N / 8) for (let j = 0; j <= N; j += N / 8) {
      const h = t.z[i * (N + 1) + j] - about.low, x = (t.j + j / N) * t.size, y = (t.i + i / N) * t.size
      p.set(x - about.x, y - about.y, h - about.bend * ((x - eye.x) ** 2 + (y - eye.y) ** 2)).project(camera)
      if (Math.abs(p.x) < 1 && Math.abs(p.y) < 1 && p.z < 1) seen.push(h)
    }
    seen.sort((a, b) => a - b)
    return seen.length ? [seen[Math.floor(0.02 * seen.length)], seen[Math.ceil(0.98 * seen.length) - 1]] : null
  }

  // ---------- opening ----------

  function close() {
    for (const [key, t] of tiles) drop(key, t)
    about = null
    complete = false
    material?.dispose()
  }
  async function open(made) {
    const { east, north, start, goal, task, variant, ...ground } = made.settings, key = JSON.stringify([ground, made.info.attempt]), low = made.info.low_m / made.settings.scale
    if (about?.key !== key) {
      if (about?.place !== made.settings.place) framed = 0
      close()
      const a = await engine.landscape(made.settings, made.info.attempt || 0)
      if (made !== current) return false
      close()
      const bend = made.settings.place ? made.settings.scale / (2 * RADIUS) : 0
      about = { ...a, key, place: made.settings.place, bend, focus: null, reach: a.step * a.cells * 2 ** (a.levels - 1) }
      if (shape?.n !== a.cells + 1) shape = triangles(a.cells)
      material = landMaterial({ vertexColors: true }, bend)
    } else if (outside) for (const p of [camera.position, orbit.target]) p.add(shift.set(about.x - east, about.y - north, about.low - low))        // the view stays where it is
    Object.assign(about, { x: east, y: north, low })
    group.position.set(-east, -north, -low)
    return true
  }
  return {
    group, open, update, patch, close,
    focus(p) { if (about) about.focus = p && { x: p.x + about.x, y: p.y + about.y } },
    range, height,
    get reach() { return about?.reach ?? 0 }, get bend() { return about?.bend ?? 0 }, get complete() { return complete }, get version() { return version }, get loading() { return busy + wanted.length }, get tiles() { return tiles },
  }
})()