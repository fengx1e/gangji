import { readCache, writeCache } from '../Store';
import { common } from '@kit.AbilityKit';
import { window } from '@kit.ArkUI';
import { Link } from '../Link';
import { Layout, layoutFor } from '../Layout';
import createWatch, { Face, Watch, Slot, detectForm } from '../engine.js';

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
  @State ratio: number = 0.5;
  @State form: string = 'round';
  @State ui: Layout = layoutFor('round');
  @State center: number = 0;
  @State face: Face = { kind:'panel',meta:'',status:'',weight:'',count:'',detail:'',next:'',percent:0,
    card:'#141820',edge:'#2B3340',btn:'#1C212A',track:'#30220D',badge:'#2B1F0B',danger:'#FF9F9D',slots:[],
    tag:'来硬的', title:'读取中', value:'', left:'', unit:'', right:'', main:'', foot:'',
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
        if (p.kind==='wheel' && this.face.kind!=='wheel') this.center=0;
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


  @Builder label(value:string,w:number,h:number,font:number,color:string,bold:boolean) {
    Text(value).width(w*this.ratio).height(h*this.ratio).maxLines(1)
      .textAlign(TextAlign.Center).fontWeight(bold?FontWeight.Bold:FontWeight.Normal).fontColor(color)
      .textOverflow({overflow:TextOverflow.Ellipsis}).minFontSize(font*this.ratio*0.72).maxFontSize(font*this.ratio)
  }

  @Builder actionKey(label:string,action:string,w:number,h:number,font:number,bg:string,ink:string) {
    Text(label).width(w*this.ratio).height(h*this.ratio).textAlign(TextAlign.Center).maxLines(1)
      .minFontSize(font*this.ratio*0.7).maxFontSize(font*this.ratio).fontColor(ink).fontWeight(FontWeight.Bold)
      .borderRadius(h*this.ratio/2).backgroundColor(bg).visibility(label?Visibility.Visible:Visibility.Hidden)
      .onClick(()=>{this.controller?.tap(action);})
  }

  @Builder metric(key:string,caption:string,value:string,unit:string) {
    Flex({direction:this.form==='pill'?FlexDirection.Row:FlexDirection.Column,
      alignItems:ItemAlign.Center,justifyContent:FlexAlign.Center}) {
      this.label(caption,this.ui.captionW,this.ui.captionH,this.ui.captionFont,'#8F9AA9',false)
      this.label(value,this.ui.valueW,this.ui.valueH,this.ui.valueFont,'#FFFFFF',true)
      this.label(unit,this.ui.unitW,this.ui.unitH,this.ui.unitFont,this.face.color,true)
    }.width(this.ui.metricW*this.ratio).height(this.ui.metricH*this.ratio)
      .backgroundColor(this.face.card).border({color:this.face.edge,width:this.ratio*2,radius:this.ratio*this.ui.metricR})
      .onClick(()=>{this.controller?.tap(key);})
  }

  @Builder actions(pad:boolean) {
    Flex({direction:this.form==='pill'?FlexDirection.ColumnReverse:FlexDirection.Row,
      alignItems:ItemAlign.Center,justifyContent:FlexAlign.SpaceBetween}) {
      this.actionKey(this.face.kind==='group'&&this.form!=='pill'?'取消':this.face.foot,
        this.face.kind==='group'?'plan':'foot',pad?this.ui.padBtnW:this.ui.btnW,pad?this.ui.padBtnH:this.ui.btnH,
        pad?this.ui.padBtnFont:this.ui.btnFont,this.face.btn,'#E2E8F0')
      this.actionKey(this.face.main,'main',pad?this.ui.padBtnW:this.ui.btnW,pad?this.ui.padBtnH:this.ui.btnH,
        pad?this.ui.padBtnFont:this.ui.btnFont,this.face.color,this.face.ink)
    }.width((pad?this.ui.padActionsW:this.ui.actionsW)*this.ratio)
      .height((pad?this.ui.padActionsH:this.ui.actionsH)*this.ratio)
  }

  @Builder keyRow(a:string,b:string,c:string) {
    Row() {
      this.actionKey(a,a==='.'?'dot':a,this.ui.padKeyW,this.ui.padKeyH,this.ui.padKeyFont,this.face.btn,'#FFFFFF')
      this.actionKey(b,b,this.ui.padKeyW,this.ui.padKeyH,this.ui.padKeyFont,this.face.btn,'#FFFFFF')
      this.actionKey(c,c==='⌫'?'back':c,this.ui.padKeyW,this.ui.padKeyH,this.ui.padKeyFont,this.face.btn,'#FFFFFF')
    }.width(this.ui.padRowW*this.ratio).height(this.ui.padRowH*this.ratio).justifyContent(FlexAlign.SpaceBetween)
  }

  @Builder rest() {
    this.actionKey('组间休息','plan',this.ui.restBadgeW,this.ui.restBadgeH,this.ui.restBadgeFont,this.face.badge,this.face.color)
    this.label(this.face.value,this.ui.clockW,this.ui.clockH,this.ui.clockFont,'#FFFFFF',true)
    if (this.form!=='round') {
      Progress({value:this.face.percent,total:100,type:ProgressType.Linear}).width('76%')
        .color(this.face.color).backgroundColor(this.face.track)
    }
    this.label(this.face.next,this.ui.nextW,this.ui.nextH,this.ui.nextFont,'#FFFFFF',true)
    this.label(this.face.detail,this.ui.subLabelW,this.ui.subLabelH,this.ui.subLabelFont,'#8F9AA9',false)
    if (this.form==='pill') {
      this.actionKey('跳过','main',410,102,46,this.face.color,this.face.ink)
      Row() {
        this.actionKey('−10','left',196,98,44,this.face.btn,'#FFFFFF')
        this.actionKey('+10','right',196,98,44,this.face.btn,'#FFFFFF')
      }.width(410*this.ratio).margin({top:this.ratio*10}).justifyContent(FlexAlign.SpaceBetween)
    } else {
      Row() {
        this.actionKey('−10','left',this.ui.smallBtnW,this.ui.smallBtnH,this.ui.smallBtnFont,this.face.btn,'#FFFFFF')
        this.actionKey('+10','right',this.ui.smallBtnW,this.ui.smallBtnH,this.ui.smallBtnFont,this.face.btn,'#FFFFFF')
        this.actionKey('跳过','main',this.ui.restPrimaryW,this.ui.smallBtnH,this.ui.smallBtnFont,this.face.color,this.face.ink)
      }.width(this.ui.restActionsW*this.ratio).margin({top:this.ui.restActionsTop*this.ratio})
        .justifyContent(FlexAlign.SpaceBetween)
    }
  }

  @Builder plan() {
    List() {
      ForEach(this.face.slots,(item:Slot,i:number)=>{
        ListItem() {
          this.actionKey(item.label,'slot'+i,this.center===i?this.ui.wBtnOnW:this.ui.wBtnOffW,
            this.center===i?this.ui.wBtnOnH:this.ui.wBtnOffH,this.center===i?this.ui.wBtnOnFont:this.ui.wBtnOffFont,
            item.type==='finish'||item.type==='resume'?this.face.color:this.face.btn,
            item.type==='finish'||item.type==='resume'?this.face.ink:item.type==='discard'?this.face.danger:'#FFFFFF')
        }.width('100%').height(this.ui.slotH*this.ratio)
      },(item:Slot,i:number)=>String(i)+item.label)
    }.width('100%').height(this.ui.wheelH*this.ratio).scrollBar(BarState.Off)
      .scrollSnapAlign(ScrollSnapAlign.CENTER).alignListItem(ListItemAlign.Center)
      .onScrollIndex((start:number,end:number,center:number)=>{this.center=center;})
  }

  build() {
    Stack() {
      if (this.face.kind==='rest' && this.form==='round') {
        Progress({value:this.face.percent,total:100,type:ProgressType.Ring})
          .width(448*this.ratio).height(448*this.ratio).color(this.face.color).backgroundColor(this.face.track)
          .style({strokeWidth:14*this.ratio})
      }
      Column() {
        if (this.face.kind!=='pad' && this.face.kind!=='panel') {
          Text(this.face.meta).width(this.ui.clockTextW*this.ratio).height(this.ui.clockTextH*this.ratio)
            .fontColor('#9AA5B4').maxLines(1).textAlign(TextAlign.Center).margin({bottom:8*this.ratio})
            .minFontSize(16*this.ratio).maxFontSize(this.ui.clockTextFont*this.ratio)
        }
        if (this.face.kind==='group') {
          this.label(this.face.title,this.ui.headingW,this.ui.headingH,this.ui.headingFont,'#FFFFFF',true)
          this.label(this.face.detail,this.ui.subLabelW,this.ui.subLabelH,this.ui.subLabelFont,'#8F9AA9',false)
          Flex({direction:this.form==='pill'?FlexDirection.Column:FlexDirection.Row,
            alignItems:ItemAlign.Center,justifyContent:FlexAlign.SpaceBetween}) {
            this.metric('weight','重量',this.face.weight,'kg')
            this.metric('count','次数',this.face.count,'次')
          }.width(this.ui.metricsW*this.ratio).height(this.ui.metricsH*this.ratio)
            .margin({top:this.ui.metricsTop*this.ratio,bottom:this.ui.metricsBottom*this.ratio})
          this.actions(false)
        } else if (this.face.kind==='edit') {
          this.label(this.face.unit,this.ui.editTagW,this.ui.editTagH,this.ui.editTagFont,this.face.color,true)
          this.label(this.face.title,this.ui.headingSmallW,this.ui.headingSmallH,this.ui.headingSmallFont,'#FFFFFF',true)
          Row() {
            this.actionKey('−','left',this.ui.stepBtnW,this.ui.stepBtnH,this.ui.stepBtnFont,this.face.btn,'#FFFFFF')
            this.actionKey(this.face.value,'unit',this.ui.editValW,this.ui.editValH,this.ui.editValFont,this.face.card,this.face.color)
            this.actionKey('+','right',this.ui.stepBtnW,this.ui.stepBtnH,this.ui.stepBtnFont,this.face.btn,'#FFFFFF')
          }.width(this.ui.stepperW*this.ratio).height(this.ui.stepperH*this.ratio).justifyContent(FlexAlign.SpaceBetween)
            .margin({top:this.ui.stepperTop*this.ratio,bottom:this.ui.stepperBottom*this.ratio})
          this.actions(false)
        } else if (this.face.kind==='pad') {
          this.label(this.face.value,this.ui.padValueW,this.ui.padValueH,this.ui.padValueFont,this.face.color,true)
          this.keyRow('1','2','3')
          this.keyRow('4','5','6')
          this.keyRow('7','8','9')
          this.keyRow(this.face.unit==='编辑重量 · 0.5 kg'?'.':'','0','⌫')
          this.actions(true)
        } else if (this.face.kind==='confirm') {
          this.label(this.face.title,this.ui.headingW,this.ui.headingH,this.ui.headingFont,'#FFFFFF',true)
          this.label(this.face.detail,this.ui.subLabelW,this.ui.subLabelH,this.ui.subLabelFont,'#8F9AA9',false)
          this.actions(false)
        } else if (this.face.kind==='rest') {
          this.rest()
        } else if (this.face.kind==='wheel') {
          this.plan()
        } else {
          this.label(this.face.tag,265,40,23,this.face.color,true)
          this.label(this.face.title,310,51,38,'#FFFFFF',true)
          this.label(this.face.value,380,76,56,'#FFFFFF',true)
          Row() {
            this.actionKey(this.face.left,'left',78,70,36,this.face.btn,'#FFFFFF')
            this.actionKey(this.face.unit,'unit',178,66,25,'#000000','#D7DDE4')
            this.actionKey(this.face.right,'right',78,70,36,this.face.btn,'#FFFFFF')
          }.width(350*this.ratio).height(86*this.ratio).justifyContent(FlexAlign.SpaceBetween)
          this.actionKey(this.face.main,'main',304,68,31,this.face.color,this.face.ink)
          this.actionKey(this.face.foot,'foot',232,50,25,'#000000','#C4C9D2')
        }
        if (this.face.kind!=='pad' && this.face.kind!=='panel') {
          this.label(this.face.status,this.ui.statusW,this.ui.statusH,this.ui.statusFont,'#8F9AA9',false)
        }
      }.width('100%').height('100%').justifyContent(FlexAlign.Center)
    }.width('100%').height('100%').backgroundColor('#000000')
      .onAreaChange((oldArea:Area,area:Area)=>{
        const width=Number(area.width);
        const height=Number(area.height);
        if (width>0 && height>0) {
          this.form=detectForm({screenWidth:width,screenHeight:height});
          this.ui=layoutFor(this.form);
          this.ratio=Math.min(width/466,height/(this.form==='pill'?975:365));
        }
      })
  }
}
