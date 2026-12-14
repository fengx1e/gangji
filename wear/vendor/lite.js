import { P2pClient, Builder, Message } from './wearengine.js'
import { bundleName, fingerprint } from './partner.js'

export default function open(receive) {
  let peer
  let ready = false
  function close() {
    const old = peer
    peer = null
    ready = false
    if (old) old.unregisterReceiver({onSuccess(){},onFailure(){}})
  }
  function send(raw) {
    if (!peer) {
      const client = new P2pClient()
      peer = client
      client.setPeerPkgName(bundleName)
      client.setPeerFingerPrint(fingerprint)
      client.registerReceiver({
        onSuccess() { if (client===peer) { ready=true; send(raw) } },
        onFailure() { if (client===peer) peer=null },
        onReceiveMessage(data) {
          if (client===peer && data && !data.isFileType) receive(data.description || data.data || data)
        }
      })
      return
    }
    if (!ready) return
    const builder = new Builder()
    builder.setDescription(raw)
    const message = new Message()
    message.builder = builder
    peer.send(message,{onSuccess(){},onFailure:close,onSendResult(){}})
  }
  return {send,close}
}
