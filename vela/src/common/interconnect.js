export function open(onData, onOpen, onError) {
  const interconnect = require('@system.interconnect')
  const channel = interconnect.instance()
  channel.onmessage = event => onData(event.data)
  channel.onopen = onOpen
  channel.onclose = event => onError(event.code || 1006)
  channel.onerror = event => onError(event.code || 1000)
  return channel
}

export function send(channel, data, fail, success) {
  channel.send({
    data,
    success() { if (success) success() },
    fail(error, code) { fail(code || (error && error.code) || 1000) }
  })
}
