import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const source = readFileSync(new URL('../src/common/cache.js', import.meta.url), 'utf8')
  .replace(/^import .*$/gm, '').replace(/^export /gm, '')

test('upgrade never reads templates and backs up unfinished sessions before trimming the journal', () => {
  const journal = {client:'watch', solo:{session:'unfinished'}, pending:[{seq:5}], archives:[{session:'finished'}]}
  const files = {'training-v2':JSON.stringify(journal), 'watch-plans-v1':'old templates'}
  let failBackup = true
  const storage = {
    get({key,success}) { assert.equal(key,'training-v2'); success(files[key]) },
    delete({key}) { delete files[key] },
    set({key,value,success,fail}) {
      if (failBackup) return fail()
      files[key] = value
      success()
    }
  }
  const load = new Function('storage',source+'\nreturn load')(storage)
  let failed = false
  load(assert.fail, () => { failed = true })
  assert.ok(failed)
  assert.equal(files['training-v2'],JSON.stringify(journal))
  failBackup = false
  let result
  load(data => { result = data }, assert.fail)
  assert.deepEqual(JSON.parse(files['training-recovery-unfinished']),journal.solo)
  assert.equal(files['watch-plans-v1'],undefined)
  delete journal.solo
  assert.deepEqual(result,journal)
  assert.deepEqual(JSON.parse(files['training-v2']),journal)
})
