import storage from '@system.storage'

const KEY = 'training-v2'
const LIBRARY = 'watch-plans-v1'

// A full or damaged template cache must never block loading the workout journal.
export function loadLibrary(done) {
  storage.get({
    key: LIBRARY,
    success(value) {
      let data
      try { data = JSON.parse(value) } catch (error) { data = null }
      done(data)
    },
    fail() { done(null) }
  })
}

export function saveLibrary(data, success, fail) {
  storage.set({ key: LIBRARY, value: JSON.stringify(data), success, fail })
}

export function load(onLoad, onError) {
  storage.get({
    key: KEY,
    success(value) {
      try {
        onLoad(value ? JSON.parse(value) : null)
      } catch (error) {
        onError()
      }
    },
    fail: onError
  })
}

export function save(cache, onSave, onError) {
  storage.set({ key: KEY, value: JSON.stringify(cache), success: onSave, fail: onError })
}
