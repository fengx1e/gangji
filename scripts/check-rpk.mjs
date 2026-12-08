import assert from 'node:assert/strict'
import { createHash, verify, X509Certificate } from 'node:crypto'
import { readFileSync } from 'node:fs'

const packageBytes = readFileSync(process.argv[2])
const end = packageBytes.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]))
assert.ok(end >= 0, 'ZIP end record is missing')
const central = packageBytes.readUInt32LE(end + 16)
assert.equal(packageBytes.toString('ascii', central - 16, central), 'RPK Sig Block 42')
const blockSize = packageBytes.readUInt32LE(central - 24)
const block = central - blockSize - 8
assert.equal(packageBytes.readUInt32LE(block), blockSize)
assert.equal(packageBytes.readUInt32LE(block + 16), 0x01000101, 'Whole-package signature is missing')

function blob(bytes, offset) {
  const size = bytes.readUInt32LE(offset)
  const start = offset + 4
  const next = start + size
  assert.ok(next <= bytes.length, 'Length-prefixed field exceeds the file')
  return { bytes: bytes.subarray(start, next), next }
}
const signer = blob(blob(packageBytes, block + 20).bytes, 0).bytes
const signed = blob(signer, 0)
const digestList = blob(signed.bytes, 0)
const certificateList = blob(signed.bytes, digestList.next)
const certificate = new X509Certificate(blob(certificateList.bytes, 0).bytes)
const signature = blob(blob(signer, signed.next).bytes, 0).bytes
const digest = blob(digestList.bytes, 0).bytes
assert.equal(signature.readUInt32LE(0), 0x0103)
assert.equal(digest.readUInt32LE(0), 0x0103)
assert.ok(verify('RSA-SHA256', signed.bytes, certificate.publicKey, blob(signature, 4).bytes),
  'RPK signer signature is invalid')

const footer = Buffer.from(packageBytes.subarray(end))
footer.writeUInt32LE(block, 16)
const sha256 = data => createHash('sha256').update(data).digest()
const sectionDigest = bytes => {
  const header = Buffer.from([0xa5, 0, 0, 0, 0])
  header.writeUInt32LE(bytes.length, 1)
  return sha256(Buffer.concat([header, bytes]))
}
const sections = [packageBytes.subarray(0, block), packageBytes.subarray(central, end), footer]
const packageDigest = sha256(Buffer.concat([Buffer.from([0x5a, 3, 0, 0, 0]), ...sections.map(sectionDigest)]))
assert.deepEqual(packageDigest, blob(digest, 4).bytes, 'RPK payload digest differs from the signed digest')
console.log(certificate.fingerprint256.replaceAll(':', '').toLowerCase())
