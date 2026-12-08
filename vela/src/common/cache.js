import storage from '@system.storage'

const KEY = 'training-v2'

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
