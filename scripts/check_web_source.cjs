// Local check for a single self-contained synthetic GLB. No upload.
const fs = require('node:fs')
const { createHash } = require('node:crypto')
const validator = require('gltf-validator')

async function main() {
  if (process.argv.length !== 3) throw Error('Expected one source GLB')
  const bytes = fs.readFileSync(process.argv[2])
  if (bytes.toString('ascii', 0, 4) !== 'glTF') throw Error('Expected binary glTF')
  const doc = JSON.parse(bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)))
  for (const resource of [...(doc.buffers || []), ...(doc.images || [])]) {
    if (resource.uri !== undefined && !resource.uri.startsWith('data:')) {
      throw Error('External resource in source GLB')
    }
  }
  const { issues, info } = await validator.validateBytes(bytes, { maxIssues: 5000 })
  console.log(validator.version(), bytes.length, createHash('sha256').update(bytes).digest('hex'))
  console.log(issues.numErrors, 'errors,', issues.numWarnings, 'warnings')
  const seen = new Set()
  for (const issue of issues.messages) {
    if (issue.severity > 1 && issue.code !== 'UNSUPPORTED_EXTENSION') continue
    if (seen.has(issue.code)) continue
    console.log(issue.code, issue.pointer, issue.message)
    seen.add(issue.code)
  }
  if (issues.numErrors || issues.truncated || !info) process.exitCode = 1
  else if (issues.numWarnings || seen.size) process.exitCode = 2
}

main().catch(error => {
  console.error(error.message)
  process.exitCode = 1
})
