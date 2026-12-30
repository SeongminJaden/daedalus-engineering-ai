// Run with gltf-validator 2.0.0-dev.3.10 available to Node. No files are changed.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const { createHash } = require('node:crypto')
const validator = require('gltf-validator')
const pins = require('../docs/physical_ai/encoder-web-615-report.json')

async function check(label, bytes, errors) {
  const result = await validator.validateBytes(bytes)
  const issues = result.issues.messages.filter(m => m.severity === 0)
  console.log(label, bytes.length, 'bytes', result.issues.numErrors, 'errors',
              result.issues.numWarnings, 'warnings', issues.map(m => [m.code, m.pointer]))
  assert.equal(result.issues.numErrors, errors.length)
  assert.deepEqual(issues.map(m => [m.code, m.pointer]), errors)
}

async function main() {
  const source = fs.readFileSync(__dirname + '/../docs/physical_ai/encoder-disk-001.glb')
  const output = fs.readFileSync(process.argv[2])
  console.log('WEB 615 / gltf-validator', validator.version())
  for (const [label, bytes] of [['source', source], ['returned', output]]) {
    const hash = createHash('sha256').update(bytes).digest('hex')
    assert.equal(hash, pins[label].sha256)
    console.log(label, hash)
  }
  await check('source', source, [])
  await check('returned', output, [['EMPTY_ENTITY', '/materials']])
  const end = 20 + output.readUInt32LE(12)
  const doc = JSON.parse(output.toString('utf8', 20, end))
  assert.deepEqual(doc.materials, [])
  assert(doc.meshes.every(m => m.primitives.every(p => !('material' in p))))
  const control = Buffer.from(output)
  const field = '"materials":[],'
  const start = control.subarray(20, end).indexOf(field)
  assert(start >= 0)
  control.fill(32, 20 + start, 20 + start + field.length)
  delete doc.materials
  assert.deepEqual(JSON.parse(control.toString('utf8', 20, end)), doc)
  assert(control.subarray(end).equals(output.subarray(end)))
  await check('omission control, unchanged BIN', control, [])
  console.log('Scope: JSON schema only. This validator does not check the Draco payload.')
}

main().catch(error => { console.error(error); process.exitCode = 1 })
