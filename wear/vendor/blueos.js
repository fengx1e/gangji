import interconnect from '@blueos.bluexlink.connectionManager'
import { bundleName, fingerprint } from './partner.js'

export default function open(receive) {
  let peer
  function close() {
    const old = peer
    peer = null
    if (old) old.close()
  }
  function send(raw) {
    if (!peer) {
      const link = interconnect.instance({package:bundleName, fingerprint:fingerprint})
      peer = link
      link.onMessage = event => {
        if (peer===link && !event.isFileType) receive(event.data)
      }
      link.onError = () => { if (peer===link) close() }
    }
    peer.send({data:JSON.parse(raw),success(){},fail(){}})
  }
  return {send,close}
}
