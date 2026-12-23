// 3D model of the rover (lib/rover.bin, packed by scripts/build_rover_model.py) with moving wishbones, dampers and wheels
const roverModel = (() => {
  const ARM = 0.06, HINGE = 0.03516, LOW = -0.023, HIGH = 0.03553
  let loading = null

  async function load() {
    const r = await fetch('lib/rover.bin')
    if (!r.ok) throw Error('rover.bin')
    const data = await r.arrayBuffer(), size = new Uint32Array(data, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, size)))
    const palette = head.palette.map(c => new THREE.Color(...c).convertSRGBToLinear()), parts = {}
    let at = 4 + size
    const take = (Type, count) => { const a = new Type(data, at, count); at += Math.ceil(a.byteLength / 4) * 4; return a }
    for (const p of head.parts) {
      const position = take(Int16Array, 3 * p.vertices), normal = take(Int8Array, 3 * p.vertices), index = take(Uint8Array, p.vertices), g = new THREE.BufferGeometry()
      const colour = new Float32Array(3 * p.vertices)
      index.forEach((c, i) => palette[c].toArray(colour, 3 * i))
      g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(position, v => v * p.scale), 3))
      g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from(normal, v => v / 127), 3))
      g.setAttribute('color', new THREE.BufferAttribute(colour, 3))
      g.setIndex(new THREE.BufferAttribute(take(Uint16Array, 3 * p.triangles), 1));
      (parts[p.name] ||= []).push(g)
    }
    return parts
  }

  async function build() {
    const parts = await (loading ||= load().catch(e => { loading = null; throw e }))
    const paint = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.05 }), group = new THREE.Group()
    const part = (name, parent) => {
      const g = new THREE.Group()
      for (const shape of parts[name]) { const m = new THREE.Mesh(shape, paint); m.castShadow = m.receiveShadow = true; g.add(m) }
      parent.add(g)
      return g
    }
    part('body', group)
    const corners = ROVER.axles.flatMap(x => [1, -1].map(side => {
      const name = side > 0 ? 'left' : 'right', g = new THREE.Group()
      g.position.set(x, side * HINGE, 0)
      group.add(g)
      const c = { side, lower: part('lower_arm_' + name, g), upper: part('upper_arm_' + name, g), upright: part('upright_' + name, g), wheel: part('wheel_' + name, g) }
      c.lower.position.z = LOW
      c.upper.position.z = HIGH
      c.shocks = ['a', 'b'].map((k, i) => {
        const pivot = new THREE.Group()
        pivot.position.set(i ? -0.025 : 0.025, 0, HIGH)
        g.add(pivot)
        part(`shock_${k}_body_${name}`, pivot)
        return { pivot, rod: part(`shock_${k}_rod_${name}`, pivot) }
      })
      return c
    }))
    const basis = new THREE.Matrix4()
    // Takes the state of physics.js. size: rover length compared with the real one
    const pose = (s, size = 1) => {
      const m = s.m
      basis.set(m[0], m[3], m[6], 0, m[1], m[4], m[7], 0, m[2], m[5], m[8], 0, 0, 0, 0, 1)
      group.quaternion.setFromRotationMatrix(basis)
      group.position.fromArray(s.p).multiplyScalar(size)
      group.scale.setScalar(size)
      corners.forEach((c, i) => {
        const w = s.wheels[i], a = Math.asin(Math.max(-0.95, Math.min(0.95, (0.00247 - w.q) / ARM))), y = c.side * ARM * Math.cos(a), z = LOW - ARM * Math.sin(a)
        c.lower.rotation.x = c.upper.rotation.x = -c.side * a
        c.upright.position.set(0, y, z)
        c.wheel.position.set(0, y + c.side * 0.02983, z + 0.02547)
        c.wheel.rotation.y = w.angle % (2 * Math.PI)
        const slide = 0.017148 * a - 0.007753
        for (const { pivot, rod } of c.shocks) {
          pivot.rotation.x = -c.side * (0.17052 * a - 0.04423)
          rod.position.set(0, c.side * (0.02085 + 0.29767 * slide), -0.06687 - 0.95467 * slide)
        }
      })
    }
    return { group, pose, dispose: () => paint.dispose() }
  }

  // Land beyond the terrain: the heights of the edge fade to the mean height. k: distance from the centre, 1 at the edge
  const FADE = [[1, 0], [1.04, 0.15], [1.25, 0.6], [1.8, 0.95], [4, 1], [25, 1]]
  const fade = k => { const i = Math.max(1, FADE.findIndex(f => f[0] >= k)), [a, b] = [FADE[i - 1], FADE[i]]; return a[1] + (b[1] - a[1]) * (k - a[0]) / (b[0] - a[0]) }

  // Heights as physics.js needs them, in units of the real rover
  function terrain(z, n, step, size, soft = () => false) {
    const half = (n - 1) * step / 2 / size, fine = step / size, mid = z.reduce((a, b) => a + b, 0) / z.length, m = (n - 1) / 2
    const node = (i, j) => {
      if (i >= 0 && j >= 0 && i < n && j < n) return z[i * n + j] / size
      const k = Math.max(Math.abs(i - m), Math.abs(j - m)) / m, h = z[Math.round((i - m) / k + m) * n + Math.round((j - m) / k + m)]
      return (h + (mid - h) * (k > 24 ? 1 : fade(k))) / size
    }
    const height = (x, y) => {
      const u = (x + half) / fine, v = (y + half) / fine, j = Math.floor(u), i = Math.floor(v), a = u - j, b = v - i
      return (node(i, j) * (1 - a) + node(i, j + 1) * a) * (1 - b) + (node(i + 1, j) * (1 - a) + node(i + 1, j + 1) * a) * b
    }
    return createRover({ step: fine, node, height, soft }, half)
  }
  return { build, terrain, FADE }
})()
