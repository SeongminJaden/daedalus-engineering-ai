// Motion-only playback of a self-contained tag-turn GLB with Three.js r187.
const fs = require('node:fs')
const { createHash } = require('node:crypto')
const { pathToFileURL } = require('node:url')

async function main() {
  if (process.argv.length !== 3) throw Error('Expected one GLB')
  const bytes = fs.readFileSync(process.argv[2])
  if (bytes.toString('ascii', 0, 4) !== 'glTF') throw Error('Expected binary glTF')
  const doc = JSON.parse(bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)))
  if (doc.buffers.length !== 1 || doc.buffers[0].uri) throw Error('Expected embedded buffer')
  const load = name => import(pathToFileURL(require.resolve('three/'+name)))
  const { GLTFLoader } = await load('addons/loaders/GLTFLoader.js')
  const loader = new GLTFLoader()
  // Keep the original nodes and animation accessors, bypass image decoding.
  const THREE = await import(pathToFileURL(require.resolve('three').replace(/three\.cjs$/, 'three.module.js')))
  loader.register(() => ({
    name: 'MotionOnly',
    loadMaterial: async () => new THREE.MeshBasicMaterial()
  }))
  const { scene, animations } = await loader.parseAsync(
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length), '')
  if (animations.length !== 1 || Math.abs(animations[0].duration - 1) > 1e-6)
    throw Error('Expected a single one-second clip')
  const [pivot, ...pins] = ['tag17-pivot', 'pin-00-0', 'pin-01-0'].map(name => {
    const matches = scene.getObjectsByProperty('name', name)
    if (matches.length !== 1) throw Error('Unresolved node: '+name)
    return matches[0]
  })
  const mixer = new THREE.AnimationMixer(scene)
  const action = mixer.clipAction(animations[0]).setLoop(THREE.LoopOnce, 1)
  action.clampWhenFinished = true
  action.play()
  mixer.update(0)
  const height = node => node.getWorldPosition(new THREE.Vector3()).y
  const start = pins.map(height)
  const inverse = pivot.getWorldQuaternion(new THREE.Quaternion()).invert()
  const rows = [0.375, 0.625, 0.875, 1].map(time => {
    mixer.setTime(time)
    const q = pivot.getWorldQuaternion(new THREE.Quaternion()).multiply(inverse)
    const x = new THREE.Vector3(1, 0, 0).applyQuaternion(q)
    return { time, yaw_deg: Math.atan2(-x.z, x.x)*180/Math.PI,
      lifts_mm: pins.map((pin, i) => (height(pin)-start[i])*1000) }
  })
  console.log(JSON.stringify({ sha256: createHash('sha256').update(bytes).digest('hex'),
    three: THREE.REVISION, rows }))
}

main().catch(error => {
  console.error(error.message)
  process.exitCode = 1
})
