import { wearEngine } from '@kit.WearEngine';
import { util } from '@kit.ArkTS';
import { common } from '@kit.AbilityKit';
import { bundleName, fingerprint, peerId } from './Partner';

// Experimental. Only probe a single P2P-capable peer with a configured identity.
// No SDK callback retires an edit. Only the phone's matching v2 ACK can do so.
export class Link {
  private client?: wearEngine.P2pClient;
  private device: string = '';
  private busy: boolean = false;
  private generation: number = 0;
  private target: wearEngine.P2pAppParam = { remoteApp: { bundleName, fingerprint } };
  private receive = (message: wearEngine.P2pMessage): void => {
    if (!this.device || !message.content || message.content.length > 4096) return;
    this.accept(util.TextDecoder.create('utf-8').decodeToString(message.content));
  };

  private context: common.UIAbilityContext;
  private accept: (frame:string)=>void;
  constructor(context: common.UIAbilityContext, accept: (frame:string)=>void) {
    this.context = context;
    this.accept = accept;
  }

  configured(): boolean { return fingerprint.length > 0 && bundleName.length > 0 && peerId.length > 0; }

  async send(raw: string): Promise<void> {
    if (!this.configured() || this.busy) return;
    const generation = this.generation;
    this.busy = true;
    try {
      if (!this.client) {
        // Device enumeration is phone-only. Lab input must be provided by the vendor test setup.
        const client = wearEngine.getP2pClient(this.context);
        const id = peerId;
        await client.registerMessageReceiver(id, this.target, this.receive);
        if (generation !== this.generation) {
          await client.unregisterMessageReceiver(id, this.target, this.receive);
          return;
        }
        this.device = id;
        this.client = client;
      }
      const result = await this.client.sendMessage(this.device, this.target,
        { content: new util.TextEncoder().encodeInto(raw) });
      if (result.code !== wearEngine.P2pResultCode.COMMUNICATION_SUCCESS) this.close();
    } catch (_) { this.close(); }
    finally { this.busy = false; }
  }

  close(): void {
    this.generation++;
    this.client?.unregisterMessageReceiver(this.device, this.target, this.receive).catch(()=>{});
    this.device = '';
    this.client = undefined;
  }
}
