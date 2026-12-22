import { WorkoutNotice } from './WorkoutNotice';
import { webview } from '@kit.ArkWeb';
import { fileIo as fs } from '@kit.CoreFileKit';
import { common } from '@kit.AbilityKit';

// Only the packaged page can access this fixed private file. Never accept a path from JS.
class SnapshotStore {
  private path: string;
  private context: common.UIAbilityContext;
  private warn: (message: string) => void;

  private notice: WorkoutNotice;

  constructor(context: common.UIAbilityContext, warn: (message: string) => void) {
    this.context = context;
    this.warn = warn;
    this.path = context.filesDir + '/training-v1.json';
    this.notice = new WorkoutNotice(context, warn);
  }

  // Keep untrusted remote pages outside the ArkWeb instance that owns the disk bridge.
  openFeedback(link: string): void {
    if (link !== 'https://github.com/fengx1e/laiyingde/issues/new' &&
        !link.startsWith('https://r0cha4lx2kh.feishu.cn/share/base/shrcnGQEtd4j6pwlEV16r98sBzc?prefill_')) return;
    this.context.openLink(link).catch(() => {
      this.warn('无法打开浏览器，请复制反馈链接');
    });
  }

  syncNotice(done: number, total: number, until: number, start: boolean): void {
    this.notice.sync(done, total, until, start);
  }

  read(): string {
    try {
      if (!fs.accessSync(this.path)) return '';
      // Reserve the empty string for first launch only. Fail closed for a damaged file.
      const raw = fs.readTextSync(this.path);
      return raw.length > 0 ? raw : 'null';
    } catch {
      return 'null';
    }
  }

  commit(data: string): boolean {
    const tmp = this.path + '.tmp';
    try {
      const file = fs.openSync(tmp, fs.OpenMode.WRITE_ONLY | fs.OpenMode.CREATE | fs.OpenMode.TRUNC);
      try {
        fs.writeSync(file.fd, data);
        fs.fsyncSync(file.fd);
      } finally {
        fs.closeSync(file);
      }
      // A short write must never replace the last known good state.
      if (fs.readTextSync(tmp) !== data) return false;
      fs.renameSync(tmp, this.path);
      return true;
    } catch {
      return false;
    }
  }
}

@Entry
@Component
struct Index {
  private controller: webview.WebviewController = new webview.WebviewController();
  private ability: common.UIAbilityContext = this.getUIContext().getHostContext() as common.UIAbilityContext;
  private store: SnapshotStore = new SnapshotStore(this.ability, (message: string) => {
    try {
      this.getUIContext().getPromptAction().showToast({ message: message });
    } catch {
      // No window is available while the app is backgrounded.
    }
  });

  onBackPress(): boolean {
    this.controller.runJavaScript('typeof strengthBack === "function" && strengthBack()')
      .then((used: string) => {
        if (used !== 'true') this.ability.moveAbilityToBackground();
      }).catch(() => { this.ability.moveAbilityToBackground(); });
    return true;
  }

  build() {
    Column() {
      Web({ src: $rawfile('phone/phone.html'), controller: this.controller })
        .backgroundColor('#050608')
        .javaScriptAccess(true)
        .domStorageAccess(true)
        .fileAccess(false)
        .blockNetwork(true)
        .javaScriptProxy({
          object: this.store,
          name: 'LaiyingdeDisk',
          methodList: ['read', 'commit', 'syncNotice', 'openFeedback'],
          controller: this.controller
        })
        .width('100%')
        .height('100%')
    }
    .backgroundColor('#050608')
    .width('100%')
    .height('100%')
  }
}
