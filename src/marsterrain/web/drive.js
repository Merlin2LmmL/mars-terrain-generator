// Test drive: a simple rover on the terrain. It shows and checks the hazard map, it does not replace a physics simulation.
const drive = (() => {
  const SOFT_SAND = 4, TIPPED = 45, SOFT_SLIP = 0.6       // slip in soft sand is an assumption
  let ground = null, rover, trail, guide = new THREE.Group(), points, state, keys = new Set(), touch = {}, frame = 0, last = 0, look = 'follow'

  const at = (x, y) => {
    const { n, step, half, z } = ground
    const u = Math.min(n - 1.001, Math.max(0, (x + half) / step)), v = Math.min(n - 1.001, Math.max(0, (y + half) / step))
    const j = Math.floor(u), i = Math.floor(v), a = u - j, b = v - i, k = i * n + j
    return (z[k] * (1 - a) + z[k + 1] * a) * (1 - b) + (z[k + n] * (1 - a) + z[k + n + 1] * a) * b
  }
  const hazard = (x, y) => {
    const { n, step, half, code } = ground, c = i => Math.min(n - 1, Math.max(0, Math.round((i + half) / step)))
    const v = code[c(y) * n + c(x)]
    return { level: v % 4, kind: Math.floor(v / 4) }
  }
  const wheels = p => [[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([f, s]) => {
    const l = f * ground.length / 2, w = s * ground.width / 2, c = Math.cos(p.yaw), d = Math.sin(p.yaw)
    return [p.x + l * c - w * d, p.y + l * d + w * c]
  })

  // What the upside-down LiDAR has hit so far, one point per 5 cm cell. Directions are random because a Livox Mid-360 never repeats its pattern either.
  const LIDAR = { x: 0.09, z: 0.28, low: -52, high: 7, range: 40, rate: 200000, noise: 0.02 }
  const NIGHT = new THREE.Color(0x14100e), DAY = new THREE.Color(SKY)
  const VIEWS = { inset: 'points', points: 'terrain', terrain: 'inset' }
  const above = new THREE.PerspectiveCamera(50, 1, 0.05, 300)
  above.up.set(0, 0, 1)
  const colour = new THREE.Color(), ray = new THREE.Vector3(), eye = new THREE.Vector3()
  let scan = null, show = 'inset'

  // Colours show the height above the plane through the terrain, otherwise a sloping terrain hides its own hills
  function relief() {
    const spots = [], half = ground.half * 0.98
    for (let i = -20; i <= 20; i++) for (let j = -20; j <= 20; j++) spots.push([i * half / 20, j * half / 20])
    const z = spots.map(q => at(...q)), xx = spots.reduce((a, q) => a + q[0] * q[0], 0)
    const [east, north] = [0, 1].map(k => spots.reduce((a, q, i) => a + q[k] * z[i], 0) / xx)
    const above = spots.map((q, i) => z[i] - east * q[0] - north * q[1]).sort((a, b) => a - b)
    return { east, north, lo: above[Math.floor(0.03 * above.length)], hi: above[Math.floor(0.97 * above.length)] }
  }

  function newScan() {
    if (scan) scene.remove(scan.points)
    const n = Math.min(1200, Math.ceil(2 * ground.half / 0.05)), g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * n * n), 3))
    g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(3 * n * n), 3, true))
    scan = { n, ...relief(), count: 0, seen: new Uint8Array(n * n), points: new THREE.Points(g, new THREE.PointsMaterial({ size: 0.045, vertexColors: true })) }
    scan.points.frustumCulled = false
    scene.add(scan.points)
  }

  // Distance along the current ray to the ground, 0 if there is nothing in range
  function hit() {
    const over = r => eye.z + r * ray.z - at(eye.x + r * ray.x, eye.y + r * ray.y)
    let last = 0.2
    for (let r = last; r < LIDAR.range; last = r, r += Math.max(ground.step, 0.012 * r)) {
      if (Math.max(Math.abs(eye.x + r * ray.x), Math.abs(eye.y + r * ray.y)) > ground.half) return 0
      if (over(r) > 0) continue
      for (let i = 0; i < 5; i++) { const m = (last + r) / 2; if (over(m) > 0) last = m; else r = m }
      return r
    }
    return 0
  }
  function measure(dt) {
    const { position, color } = scan.points.geometry.attributes, first = scan.count, cell = 2 * ground.half / scan.n
    rover.updateMatrixWorld()
    eye.set(LIDAR.x, 0, LIDAR.z).applyMatrix4(rover.matrixWorld)
    for (let k = 0; k < LIDAR.rate * dt; k++) {
      const a = Math.random() * 2 * Math.PI, e = (LIDAR.low + Math.random() * (LIDAR.high - LIDAR.low)) * Math.PI / 180
      ray.set(Math.cos(a) * Math.cos(e), Math.sin(a) * Math.cos(e), Math.sin(e)).transformDirection(rover.matrixWorld)
      let r = hit()
      if (!r) continue
      r += 2 * LIDAR.noise * (Math.random() + Math.random() + Math.random() - 1.5)
      const x = eye.x + r * ray.x, y = eye.y + r * ray.y, z = eye.z + r * ray.z
      const c = Math.floor((y + ground.half) / cell) * scan.n + Math.floor((x + ground.half) / cell)
      if (scan.seen[c] !== 0) continue
      scan.seen[c] = 1
      position.setXYZ(scan.count, x, y, z)
      const high = (z - scan.east * x - scan.north * y - scan.lo) / (scan.hi - scan.lo || 1)
      colour.setHSL(0.68 * (1 - Math.max(0, Math.min(1, high))), 0.9, 0.55).convertSRGBToLinear()
      color.setXYZ(scan.count++, colour.r, colour.g, colour.b)
    }
    for (const b of [position, color]) {
      b.updateRange = { offset: 3 * first, count: 3 * (scan.count - first) }
      b.needsUpdate = scan.count > first
    }
    scan.points.geometry.setDrawRange(0, scan.count)
  }
  function present(mode) {
    scan.points.visible = mode !== 'terrain'
    model.children.forEach(m => { if (!model.marks?.includes(m)) m.visible = mode !== 'points' })
    scene.background = mode === 'points' ? NIGHT : DAY
    scene.fog.color.copy(scene.background)
  }
  // Main view, and in the corner the map as the LiDAR builds it
  function render() {
    present(show === 'points' ? 'points' : 'terrain')
    draw()
    if (show !== 'inset') return
    const { clientWidth: W, clientHeight: H } = renderer.domElement, w = Math.min(380, 0.42 * W), h = 0.75 * w, k = ground.length, s = state
    above.position.set(s.x - 7 * k * Math.cos(s.yaw), s.y - 7 * k * Math.sin(s.yaw), s.z + 9 * k)
    above.lookAt(s.x + 2.5 * k * Math.cos(s.yaw), s.y + 2.5 * k * Math.sin(s.yaw), s.z)
    above.aspect = w / h
    above.updateProjectionMatrix()
    present('points')
    renderer.setScissorTest(true)
    renderer.setViewport(W - w - 14, 14, w, h)
    renderer.setScissor(W - w - 14, 14, w, h)
    renderer.render(scene, above)
    renderer.setScissorTest(false)
    renderer.setViewport(0, 0, W, H)
  }

  // Body on its four wheels: height, pitch (nose up) and roll (left side up)
  function pose(p) {
    const [fl, fr, rl, rr] = wheels(p).map(w => at(...w))
    return { z: (fl + fr + rl + rr) / 4, pitch: Math.atan2((fl + fr - rl - rr) / 2, ground.length), roll: Math.atan2((fl + rl - fr - rr) / 2, ground.width) }
  }
  const tilt = q => Math.acos(Math.cos(q.pitch) * Math.cos(q.roll)) * 180 / Math.PI

  function advance(dt, throttle, turn) {
    const s = state, limit = values.step_limit
    if (s.over) return
    s.time += dt
    const speed = ground.length * 2.5, rate = 1.6
    s.v += Math.max(-3 * speed * dt, Math.min(3 * speed * dt, throttle * speed - s.v))
    s.w += Math.max(-8 * dt, Math.min(8 * dt, (throttle < 0 ? -turn : turn) * rate - s.w))
    const spots = wheels(s), soft = spots.filter(w => hazard(...w).kind === SOFT_SAND).length / 4
    s.note = soft && Math.abs(s.v) > 0.01 ? 'slip' : ''
    const go = s.v * (1 - SOFT_SLIP * soft), next = { x: s.x + go * dt * Math.cos(s.yaw), y: s.y + go * dt * Math.sin(s.yaw), yaw: s.yaw + s.w * dt }
    const r = values.wheel / 2 * Math.sign(go), c = Math.cos(next.yaw), d = Math.sin(next.yaw)
    const rise = wheels(next).map(([x, y], i) => at(x + r * c, y + r * d) - at(...spots[i]))
    const edge = wheels(next).some(w => Math.max(Math.abs(w[0]), Math.abs(w[1])) > ground.half - 0.02)
    if (edge) s.note = 'edge'
    else if (Math.max(...rise) > limit) s.note = 'high'
    else if (Math.min(...rise) < -limit) s.note = 'deep'
    if (['edge', 'high', 'deep'].includes(s.note)) { s.v = 0; s.blocked += dt } else {
      s.distance += Math.hypot(next.x - s.x, next.y - s.y)
      Object.assign(s, next)
    }
    let q = pose(s)
    const lean = tilt(q)
    if (lean > values.slope_limit) {
      s.note = 'steep'
      const e = 0.05, gx = (at(s.x + e, s.y) - at(s.x - e, s.y)) / (2 * e), gy = (at(s.x, s.y + e) - at(s.x, s.y - e)) / (2 * e), g = Math.hypot(gx, gy) || 1
      const slide = speed * Math.sin((lean - values.slope_limit) * Math.PI / 180) * 2 * dt, m = ground.half - ground.length
      s.x = Math.max(-m, Math.min(m, s.x - gx / g * slide))
      s.y = Math.max(-m, Math.min(m, s.y - gy / g * slide))
      q = pose(s)
    }
    if (lean > TIPPED) { s.note = 'tipped'; s.over = true }
    if (current.task && Math.hypot(s.x - current.task.goal.x, s.y - current.task.goal.y) < ground.length) { s.note = 'goal'; s.over = true }
    Object.assign(s, q, { lean, under: hazard(s.x, s.y).level })
    const n = points.length / 3
    if (Math.hypot(s.x - points[3 * n - 3], s.y - points[3 * n - 2]) > 0.1) points.push(s.x, s.y, s.z + 0.05)
  }

  function build() {
    const g = new THREE.Group(), L = ground.length, W = ground.width, r = values.wheel / 2
    const paint = c => new THREE.MeshLambertMaterial({ color: new THREE.Color(c).convertSRGBToLinear() })
    const part = (shape, colour, x, y, z) => { const m = new THREE.Mesh(shape, paint(colour)); m.position.set(x, y, z); m.castShadow = true; g.add(m); return m }
    part(new THREE.BoxGeometry(L * 0.95, W * 0.6, r * 1.3), 0xe9e6df, 0, 0, r * 1.8)
    part(new THREE.BoxGeometry(L * 0.3, W * 0.4, r * 0.5), 0x3b3f45, -L * 0.2, 0, r * 2.7)
    part(new THREE.CylinderGeometry(r * 0.55, r * 0.55, r * 0.9, 20), 0x23272c, L * 0.18, 0, r * 3).rotation.x = Math.PI / 2
    for (const f of [1, -1]) for (const s of [1, -1]) part(new THREE.CylinderGeometry(r, r, W * 0.18, 22), 0x2b2724, f * L / 2, s * W / 2, r)
    return g
  }

  function place() {
    const s = state
    rover.position.set(s.x, s.y, s.z)
    rover.rotation.set(s.roll, -s.pitch, s.yaw, 'ZYX')
    const line = new THREE.BufferGeometry()
    line.setAttribute('position', new THREE.Float32BufferAttribute(points, 3))
    trail.geometry.dispose()
    trail.geometry = line
    const c = Math.cos(s.yaw), d = Math.sin(s.yaw), k = ground.length
    if (look === 'follow') {
      const eye = new THREE.Vector3(s.x - 4.2 * k * c, s.y - 4.2 * k * d, 0)
      eye.z = Math.max(s.z + 2.1 * k, at(eye.x, eye.y) + 0.8 * k)
      camera.position.lerp(eye, state.fresh ? 1 : 0.12)
      camera.lookAt(s.x + 1.5 * k * c, s.y + 1.5 * k * d, s.z + 0.3 * k)
    } else if (look === 'rover') {
      camera.position.set(s.x + 0.3 * k * c, s.y + 0.3 * k * d, s.z + values.wheel * 1.9)
      camera.lookAt(s.x + 5 * k * c, s.y + 5 * k * d, s.z + values.wheel * 1.4 + 5 * k * Math.tan(s.pitch) * 0.6)
    } else orbit.target.set(s.x, s.y, s.z)
    state.fresh = false
  }

  function report() {
    const s = state, rows = [[t('driven'), num(s.distance) + ' m'], [t('mapped'), num(100 * scan.count / scan.n ** 2, 0) + ' %'], [t('tilt'), num(s.lean, 0) + '°'], [t('underground'), t(['safe', 'risky', 'impassable'][s.under])]]
    $('driveFacts').textContent = rows.map(r => r.join(' ')).join('   ')
    $('driveNote').textContent = s.note === 'goal' ? t('arrived')(num(s.distance), num(current.task.safe_path_m)) : s.note ? t('drive_' + s.note) : ''
    $('driveNote').className = s.note === 'goal' ? 'good' : s.note ? 'warn' : ''
  }

  function input() {
    const on = (...k) => k.some(x => keys.has(x) || touch[x]), pad = [...(navigator.getGamepads?.() || [])].find(Boolean), dead = v => Math.abs(v) < 0.12 ? 0 : v
    let throttle = on('w', 'arrowup') - on('s', 'arrowdown'), turn = on('a', 'arrowleft') - on('d', 'arrowright')
    if (pad) { throttle ||= -dead(pad.axes[1]); turn ||= -dead(pad.axes[0]) }
    return [throttle, turn]
  }
  function tick(now) {
    const dt = Math.min(0.05, (now - last) / 1000 || 0)
    last = now
    advance(dt, ...input())
    place()
    report()
    if (look === 'free') orbit.update()
    measure(dt)
    render()
    frame = requestAnimationFrame(tick)
  }

  function reset() {
    const a = current.task?.start || { x: 0, y: 0, yaw: 0 }
    state = { x: a.x, y: a.y, yaw: a.yaw, v: 0, w: 0, distance: 0, time: 0, blocked: 0, note: '', over: false, fresh: true, lean: 0, under: 0 }
    Object.assign(state, pose(state))
    points = [state.x, state.y, state.z + 0.05]
    newScan()
  }
  async function start() {
    stop()
    const data = new Float32Array(await engine.ground(current.id)), n = data[0], step = data[1]
    ground = { n, step, half: (n - 1) * step / 2, z: data.subarray(2, 2 + n * n), code: data.subarray(2 + n * n), length: values.rover_length, width: values.rover_width }
    reset()
    rover = build()
    trail = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: new THREE.Color(0x2f7fb8).convertSRGBToLinear() }))
    trail.frustumCulled = false
    scene.add(rover, trail)
    model.marks?.forEach(m => { m.visible = false })
    if (current.task) {
      guide = new THREE.Line(new THREE.BufferGeometry().setFromPoints(current.task.path.map(q => new THREE.Vector3(q[0], q[1], q[2] + 0.03))), new THREE.LineBasicMaterial({ color: 0xffffff }))
      scene.add(guide)
      model.marks[2].visible = true
    }
    document.activeElement?.blur()
    $('drive').hidden = false
    document.body.classList.add('driving')
    orbit.enabled = look === 'free'
    last = performance.now()
    frame = requestAnimationFrame(tick)
  }
  function stop() {
    if (!ground) return
    cancelAnimationFrame(frame)
    present('terrain')
    scene.remove(rover, trail, guide, scan.points)
    model?.marks?.forEach(m => { m.visible = true })
    ground = null
    keys.clear()
    $('drive').hidden = true
    document.body.classList.remove('driving')
    orbit.enabled = true
    framed = 0
    home()
  }
  function change() {
    look = { follow: 'rover', rover: 'free', free: 'follow' }[look]
    orbit.enabled = look === 'free'
    if (look === 'free') camera.position.set(state.x - 2, state.y - 2, state.z + 2.5)
    state.fresh = true
  }

  function switchView() { show = VIEWS[show] }

  const DRIVE_KEYS = ['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright']
  addEventListener('keydown', e => {
    if (!ground || /INPUT|SELECT/.test(e.target.tagName)) return
    const k = e.key.toLowerCase()
    if (DRIVE_KEYS.includes(k)) { keys.add(k); e.preventDefault() }
    if (k === 'c') change()
    if (k === 'l') switchView()
    if (k === 'r') reset()
    if (k === 'escape') stop()
  })
  addEventListener('keyup', e => keys.delete(e.key.toLowerCase()))
  addEventListener('blur', () => keys.clear())
  document.querySelectorAll('#pad button').forEach(b => {
    b.onpointerdown = () => { touch[b.dataset.key] = true }
    b.onpointerup = b.onpointerleave = b.onpointercancel = () => { touch[b.dataset.key] = false }
  })
  $('driveCamera').onclick = change
  $('driveLidar').onclick = switchView
  $('driveReset').onclick = reset
  $('driveStop').onclick = stop
  $('driveStart').onclick = () => start().catch(e => say(e.message, true))
  return { start, stop, advance, get state() { return state }, measure, get scan() { return scan }, get active() { return !!ground } }
})()
