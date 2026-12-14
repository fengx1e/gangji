import { readCache, writeCache } from '../Store';
import { common } from '@kit.AbilityKit';
import { window } from '@kit.ArkUI';
import { Link } from '../Link';
import createWatch, { Face, Watch } from '../engine.js';

@Entry
@Component
struct Index {
  private context: common.UIAbilityContext = this.getUIContext().getHostContext() as common.UIAbilityContext;
  private path: string = this.context.filesDir + '/gangji-v1.json';
  private controller?: Watch;
  private link: Link = new Link(this.context,(frame:string)=>{ this.controller?.receive(frame); });
  private timer: number = -1;
  private visible: boolean = false;
  private screen?: window.Window;
  @State face: Face = { tag:'杠迹', title:'读取中', value:'', left:'', unit:'', right:'', main:'', foot:'',
    color:'#C8FF2E',ink:'#080B08',running:false,linked:false };

  private light(): void {
    this.screen?.setWindowKeepScreenOn(this.visible && this.face.running).catch(()=>{});
  }

  aboutToAppear(): void {
    const raw = readCache(this.path);
    this.controller = createWatch(raw, (data:string,done:(ok:boolean)=>void) => done(writeCache(this.path,data)),
      this.link.configured() ? (frame:string)=>{ this.link.send(frame); } : null, (p:Face) => {
        if (!p.linked && this.face.linked) this.link.close();
        const changed = this.face.running !== p.running;
        this.face = p;
        if (changed) this.light();
      });
    this.controller.tick();
    window.getLastWindow(this.context).then((w:window.Window)=>{ this.screen=w; this.light(); }).catch(()=>{});
  }

  onPageShow(): void {
    this.visible=true;
    this.light();
    this.controller?.tick();
    if (this.timer < 0) this.timer = setInterval(()=>{this.controller?.tick();},500);
  }
  onPageHide(): void {
    this.visible=false;
    this.link.close();
    this.light();
    clearInterval(this.timer);
    this.timer=-1;
  }
  aboutToDisappear(): void { this.onPageHide(); }

  @Builder step(label:string,key:string) {
    Button(label).width('24%').height('96%').fontSize('16vp').fontColor(Color.White)
      .visibility(label ? Visibility.Visible : Visibility.Hidden)
      .backgroundColor('#22262C').onClick(()=>{this.controller?.tap(key);})
  }

  build() {
    Column() {
      Text(this.face.tag).onClick(()=>{this.controller?.tap('tag');}).width('61%').height('9%').fontColor(this.face.color).maxLines(1)
        .minFontSize('8vp').maxFontSize('13vp').textAlign(TextAlign.Center)
      Text(this.face.title).width('75%').height('10%').fontColor(Color.White).maxLines(1)
        .minFontSize('11vp').maxFontSize('19vp').fontWeight(FontWeight.Medium)
        .textOverflow({overflow:TextOverflow.Ellipsis}).textAlign(TextAlign.Center)
      Text(this.face.value).width('90%').height('18%').fontColor(Color.White).maxLines(1)
        .minFontSize('18vp').maxFontSize('38vp').fontWeight(FontWeight.Bold).textAlign(TextAlign.Center)
        .onClick(()=>{this.controller?.tap('unit');})
      Row() {
        this.step(this.face.left,'left')
        Text(this.face.unit).width('46%').height('100%').fontColor('#D7DDE4')
          .minFontSize('10vp').maxFontSize('16vp').maxLines(1).textAlign(TextAlign.Center)
          .onClick(()=>{this.controller?.tap('unit');})
        this.step(this.face.right,'right')
      }.width('82%').height('16%').justifyContent(FlexAlign.SpaceBetween)
      Button(this.face.main).backgroundColor(this.face.color).fontColor(this.face.ink)
        .fontWeight(FontWeight.Bold).fontSize('16vp').width('70%').height('16%').margin({top:'2%'})
        .visibility(this.face.main ? Visibility.Visible : Visibility.Hidden)
        .onClick(()=>{this.controller?.tap('main');})
      Text(this.face.foot).width('58%').height('12%').fontColor('#C4C9D2')
        .minFontSize('10vp').maxFontSize('14vp').maxLines(1).textAlign(TextAlign.Center)
        .onClick(()=>{this.controller?.tap('foot');})
    }.width('100%').height('100%').backgroundColor('#050608').justifyContent(FlexAlign.Center)
  }
}
