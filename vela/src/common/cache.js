import storage from '@system.storage'

const KEY = 'training-v2'
export function load(onLoad, onError) {
  // Drop the old template copy without ever loading it into JS memory.
  if (typeof storage.delete === 'function') storage.delete({ key: 'watch-plans-v1', fail() {} })
  storage.get({
    key: KEY,
    success(value) {
      try {
        const cache = value ? JSON.parse(value) : null
        if (!cache || !cache.solo) {
          onLoad(cache)
          return
        }
        // Preserve an unfinished legacy workout separately. Never finish it on the user's behalf.
        const solo = cache.solo
        delete cache.solo
        storage.set({
          key: 'training-recovery-' + solo.session, value: JSON.stringify(solo),
          success() { save(cache, () => onLoad(cache), onError) },
          fail: onError
        })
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
