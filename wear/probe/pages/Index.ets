import { common } from '@kit.AbilityKit';
import { util } from '@kit.ArkTS';
import { wearEngine } from '@kit.WearEngine';
import { createProbe, Probe } from '../engine.js';
import { bundleName, fingerprint } from '../Partner';
import { readCache, writeCache } from '../Store';

@Entry
@Component
struct Index {
  private context: common.UIAbilityContext = this.getUIContext().getHostContext() as common.UIAbilityContext;
  private path: string = this.context.filesDir + '/sample.json';
  private probe?: Probe;
  private peer: wearEngine.P2pAppParam = { remoteApp: { bundleName, fingerprint } };
  private client?: wearEngine.P2pClient;
  private selected: string = '';
  private generation: number = 0;
  @State summary: string = '';
  @State status: string = '尚未连接';
  @State choices: wearEngine.Device[] = [];
  @State busy: boolean = false;
  @State received: number = 0;

  aboutToAppear(): void {
    try {
      this.probe = createProbe(readCache(this.path), (raw:string):boolean=>writeCache(this.path,raw));
      this.summary = this.probe.label();
      if (!fingerprint) this.status='当前包未配置表端身份，仅可本地演示';
    } catch (_) { this.status='无法读写示例记录，已保留原文件'; }
  }

  private callback = (message: wearEngine.P2pMessage): void => {
    if (!this.client || !this.probe || !message.content || message.content.length > 4096) return;
    try {
      const raw = util.TextDecoder.create('utf-8').decodeToString(message.content);
      const reply = this.probe.receive(raw);
      this.received++;
      this.summary=this.probe.label();
      if (reply) this.send(reply);
    } catch (_) { this.status='接收或写入失败，未发送确认'; }
  };

  private disconnect(): void {
    this.generation++;
    this.client?.unregisterMessageReceiver(this.selected,this.peer,this.callback).catch(()=>{});
    this.client=undefined;
    this.selected='';
    this.choices=[];
  }

  onPageHide(): void { this.disconnect(); this.status='已停止联调'; }

  private async discover(): Promise<void> {
    this.disconnect();
    this.busy=true;
    const generation=this.generation;
    try {
      const devices=await wearEngine.getDeviceClient(this.context).getConnectedDevices();
      if (generation!==this.generation) return;
      this.choices=devices;
      this.status=devices.length?'请选择已连接的测试设备':'没有已连接设备，保留原配对';
    } catch (_) { this.status='查询失败，请核对 Wear Engine 服务授权'; }
    finally { this.busy=false; }
  }

  private async connect(device: wearEngine.Device): Promise<void> {
    this.busy=true;
    const generation=this.generation;
    try {
      if (!(await device.isWearEngineCapabilitySupported(wearEngine.WearEngineCapability.P2P_COMMUNICATION))) {
        this.status='该设备未报告应用间通信能力';
        return;
      }
      if (generation!==this.generation) return;
      const client=wearEngine.getP2pClient(this.context);
      await client.registerMessageReceiver(device.randomId,this.peer,this.callback);
      if (generation!==this.generation) {
        await client.unregisterMessageReceiver(device.randomId,this.peer,this.callback);
        return;
      }
      this.selected=device.randomId;
      this.client=client;
      this.choices=[];
      this.received=0;
      this.status='已注册，等待表端消息';
      if (this.probe) this.send(this.probe.snapshot());
    } catch (_) { this.status='注册失败，请检查服务和对端身份'; }
    finally { this.busy=false; }
  }

  private async send(raw:string): Promise<void> {
    if (!this.client) return;
    const generation=this.generation;
    try {
      const result=await this.client.sendMessage(this.selected,this.peer,
        {content:new util.TextEncoder().encodeInto(raw)});
      if (generation===this.generation) {
        this.status=result.code===wearEngine.P2pResultCode.COMMUNICATION_SUCCESS?
          '已发送，请核对表端显示':'发送结果 '+String(result.code);
      }
    } catch (_) { this.status='发送失败，请重新选择测试设备'; }
  }

  private update(reset:boolean): void {
    if (!this.probe) return;
    try {
      if (reset) this.probe.reset();
      else this.probe.adjust();
      this.summary=this.probe.label();
      this.send(this.probe.snapshot());
    } catch (_) { this.status='示例写入失败，未向表端发送'; }
  }

  build() {
    Scroll() {
      Column({space:18}) {
        Text('来硬的  /  手机联调').fontColor('#C8FF2E').fontSize(20).fontWeight(FontWeight.Bold)
        Text('仅用模拟数据 · 退到后台会断开').fontColor('#B7BFC9').fontSize(14)
        Text(this.summary).fontSize(28).fontColor(Color.White).lineHeight(42)
        Button('当前组 +0.5 kg').width('100%').backgroundColor('#C8FF2E').fontColor('#080B08')
          .onClick(()=>{this.update(false);})
        Button('另开示例训练').width('100%').backgroundColor('#282D34').onClick(()=>{this.update(true);})
        Text(this.status).fontColor(Color.White)
        Text('收到消息 '+this.received+' 条').fontColor('#B7BFC9')
        Button('选择已连接设备').width('100%').enabled(!this.busy && !!fingerprint && !!this.probe)
          .onClick(()=>{this.discover();})
        ForEach(this.choices,(device:wearEngine.Device)=>{
          Button(device.name || device.model || '穿戴设备').enabled(!this.busy)
            .onClick(()=>{this.connect(device);})
        },(device:wearEngine.Device)=>device.randomId)
      }.padding(28).width('100%')
    }.width('100%').height('100%').backgroundColor('#080A0C')
  }
}
