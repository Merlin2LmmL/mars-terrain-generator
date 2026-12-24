// In the view: flying through the landscape, moving the terrain and setting its start and goal
const tools = (() => {
  const canvas = renderer.domElement, keys = new Set(), ray = new THREE.Raycaster(), mouse = new THREE.Vector2(), NAMES = ['place', 'start', 'goal']
  let active = null, from = null, down = null, last = 0

  // ---------- ground under a point of the view ----------

  function ground(x, y) {
    if (wide()) return landscape.height(x, y) - landscape.bend * ((x - camera.position.x) ** 2 + (y - camera.position.y) ** 2)
    const { half, z, n, step, lo } = model, i = Math.round((y + half) / step), j = Math.round((x + half) / step)
    return i >= 0 && j >= 0 && i < n && j < n ? z[i * n + j] : lo
  }
  // u, v: -1 to 1 across the view
  function under(u, v) {
    ray.setFromCamera(mouse.set(u, v), camera)
    const { origin, direction } = ray.ray, top = wide() ? 3 * landscape.reach : 20 * model.half, at = k => origin.clone().addScaledVector(direction, k)
    const above = k => { const p = at(k); return p.z - ground(p.x, p.y) }
    let before = 0
    for (let k = 0.05; k < top;) {
      const h = above(k)
      if (h < 0) {
        for (let r = 0; r < 20; r++) { const middle = (before + k) / 2; if (above(middle) < 0) k = middle; else before = middle }
        return at(k)
      }
      before = k
      k += Math.max(0.02, 0.4 * h, 0.002 * k)
    }
    return null
  }
  const pointed = e => { const r = canvas.getBoundingClientRect(); return under(2 * (e.clientX - r.left) / r.width - 1, 1 - 2 * (e.clientY - r.top) / r.height) }

  // ---------- flying ----------

  const flying = () => model && wide() && !drive.active
  const high = () => Math.max(1, camera.position.z - landscape.height(camera.position.x, camera.position.y))
  function fly(now) {
    if (!keys.size || !flying()) { last = 0; return }
    const dt = Math.min(0.1, (now - (last || now)) / 1000), v = high() * (keys.has('shift') ? 4 : 1) * dt, on = (a, b) => keys.has(a) - keys.has(b)
    const ahead = camera.getWorldDirection(new THREE.Vector3()).setZ(0).normalize(), way = new THREE.Vector3(ahead.y, -ahead.x, 0).multiplyScalar(on('d', 'a')).addScaledVector(ahead, on('w', 's')).setZ(on('e', 'q')).multiplyScalar(v)
    last = now
    camera.position.add(way)
    orbit.target.add(way)
    draw()
    requestAnimationFrame(fly)
  }
  function press(k) {
    const still = !keys.size
    keys.add(k)
    if (still) requestAnimationFrame(fly)
  }
  addEventListener('keydown', e => {
    const k = e.key.toLowerCase()
    if (k === 'escape') choose(null)
    if (!flying() || e.ctrlKey || e.metaKey || e.altKey || !['w', 'a', 's', 'd', 'q', 'e', 'shift'].includes(k) || e.target.matches?.('select, input:not([type=range], [type=checkbox])')) return
    press(k)
  })
  addEventListener('keyup', e => keys.delete(e.key.toLowerCase()))
  addEventListener('blur', () => keys.clear())
  document.querySelectorAll('#pad button').forEach(b => {
    b.addEventListener('pointerdown', () => { if (flying()) press(b.dataset.key) })
    for (const end of ['pointerup', 'pointerleave', 'pointercancel']) b.addEventListener(end, () => keys.delete(b.dataset.key))
  })
  // Turning and zooming aim at the ground in the middle of the view
  orbit.addEventListener('start', () => {
    if (!flying()) return
    const far = Math.min(under(0, 0)?.distanceTo(camera.position) ?? 4 * high(), 0.9 * orbit.maxDistance)
    camera.getWorldDirection(orbit.target).multiplyScalar(far).add(camera.position)
  })

  // ---------- marks ----------

  const N = 32, sheet = new THREE.PlaneGeometry(1, 1, N, N), over = { transparent: true, depthTest: false, fog: false }
  const square = new THREE.Group(), tip = arrow('#1f5f8b')
  const edge = [0, 1, 2, 3].flatMap(s => [...Array(N).keys()].map(k => [k, k * (N + 1) + N, N * (N + 1) + N - k, (N - k) * (N + 1)][s])), border = new THREE.BufferGeometry()
  border.setAttribute('position', sheet.attributes.position)
  border.setIndex(edge)
  square.add(new THREE.Mesh(sheet, new THREE.MeshBasicMaterial({ color: 0x257de0, opacity: 0.3, ...over })), new THREE.LineLoop(border, new THREE.LineBasicMaterial({ color: 0xffffff, ...over })))
  square.children.forEach(m => { m.frustumCulled = false; m.renderOrder = 1 })
  square.visible = tip.visible = false
  scene.add(square, tip)
  function outline(p) {
    const a = sheet.attributes.position, size = values.size
    for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) { const x = p.x + size * (j / N - 0.5), y = p.y + size * (0.5 - i / N); a.setXYZ(i * (N + 1) + j, x, y, ground(x, y)) }
    a.needsUpdate = true
    square.visible = true
  }

  // ---------- terrain, start and goal ----------

  const inside = p => Math.max(Math.abs(p[0]), Math.abs(p[1])) <= values.size / 2
  const pose = name => values[name] ? values[name].split(',').map(Number) : null
  const write = (name, p) => { values[name] = p ? p.map((v, k) => +v.toFixed(k < 2 ? 2 : 0)).join() : '' }
  // Poses that no longer lie on the terrain are dropped
  function fit() { for (const name of ['start', 'goal']) if (pose(name) && !inside(pose(name))) write(name, null) }

  function move(east, north) {
    const by = [east - values.east, north - values.north]
    for (const name of ['start', 'goal']) { const p = pose(name); if (p) { p[0] -= by[0]; p[1] -= by[1]; write(name, inside(p) ? p : null) } }
    Object.assign(values, { east, north, variant: current.info.attempt || 0 })
    place.refresh()
    refresh()
    return make(false)
  }
  async function set(name, p) {
    if (p && !inside(p)) return say(t('outside'), true)
    write(name, p)
    values.variant = current.info.attempt || 0
    refresh()
    const ground = ({ start, goal, task, variant, ...rest }) => JSON.stringify(rest)
    if (running || current.preview || current.id === 'start' || ground(current.settings) !== ground(values)) return make(false)
    writeLink()
    try {
      Object.assign(current, await engine.plan(current.id, values), { settings: { ...values } })
      say(current.task && current.task.safe_path_m === null ? t('nopath') : '', true)
      poses(model, current)
      surroundings.arrange()
      facts()
      draw()
    } catch { make(false) }
  }

  // Numbers beside the view
  function refresh() {
    const rows = NAMES.map(name => {
      const row = document.createElement('div'), p = name === 'place' ? [values.east, values.north] : pose(name) ?? [], label = document.createElement('span'), undo = document.createElement('button')
      label.textContent = t(name === 'place' ? 'lay' : name)
      const inputs = [0, 1, 2].slice(0, name === 'place' ? 2 : 3).map(k => {
        const i = Object.assign(document.createElement('input'), { type: 'number', step: k < 2 ? 0.1 : 5, value: p[k] ?? '' })
        i.setAttribute('aria-label', `${label.textContent} ${['x', 'y', '°'][k]}`)
        return i
      })
      for (const i of inputs) i.onchange = () => {
        const v = inputs.map(i => i.value === '' ? NaN : +i.value)
        if (name === 'place') return move(v[0] || 0, v[1] || 0)
        if (Number.isFinite(v[0]) && Number.isFinite(v[1])) set(name, Number.isFinite(v[2]) ? v : v.slice(0, 2))
      }
      Object.assign(undo, { className: 'undo', textContent: '↺', title: t('reset'), onclick: () => name === 'place' ? move(0, 0) : set(name, null) })
      undo.classList.toggle('on', name === 'place' ? !!(values.east || values.north) : !!values[name])
      row.append(label, ...inputs, ...(name === 'place' ? [document.createElement('i')] : []), undo)
      return row
    }), head = document.createElement('div')
    head.className = 'head'
    head.append(...['', 'x (m)', 'y (m)', '°', ''].map(text => Object.assign(document.createElement('span'), { textContent: text })))
    $('poses').replaceChildren(head, ...rows)
  }

  // ---------- setting them in the view ----------

  async function choose(name) {
    active = active === name ? null : name
    document.querySelectorAll('#setters button').forEach(b => b.setAttribute('aria-pressed', b.dataset.set === active))
    canvas.style.cursor = active ? 'crosshair' : ''
    orbit.enableRotate = !active || active === 'place'
    square.visible = tip.visible = false
    from = null
    if (active === 'place' && !outside) await widen(true)
    draw()
  }
  $('setters').onclick = e => { if (e.target.dataset.set && model) choose(e.target.dataset.set).catch(e => say(e.message, true)) }

  const angle = (a, b) => Math.atan2(b.y - a.y, b.x - a.x)
  canvas.addEventListener('pointerdown', e => {
    if (!active || e.button) return
    down = [e.clientX, e.clientY]
    if (active === 'place') return
    from = pointed(e)
    if (!from) return
    tip.position.copy(from).z += 0.05
    tip.rotation.z = 0
    tip.scale.setScalar(model.half / 15)
    tip.material.color.set(active === 'start' ? '#1f5f8b' : '#a5352a').convertSRGBToLinear()
    tip.visible = true
    draw()
  })
  canvas.addEventListener('pointermove', e => {
    if (!active) return
    if (active === 'place') {
      const p = !e.buttons && pointed(e)
      if (p) outline(p)
      else square.visible = false
    } else if (from) {
      const p = pointed(e)
      if (p) tip.rotation.z = angle(from, p)
    }
    draw()
  })
  canvas.addEventListener('pointerup', e => {
    if (!active || !down) return
    const dragged = Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6, p = pointed(e), name = active, start = from
    down = null
    if (name === 'place') {
      if (dragged || !p) return
      choose(null)
      move(+(values.east + p.x).toFixed(1), +(values.north + p.y).toFixed(1))
    } else if (start) {
      choose(null)
      set(name, [start.x, start.y, ...(dragged && p ? [angle(start, p) * 180 / Math.PI] : [])])
    }
  })
  return { refresh, fit, choose, move, set, under, press, keys, get active() { return active } }
})()
