import { UIAbility } from '@kit.AbilityKit';
import { window } from '@kit.ArkUI';

export default class EntryAbility extends UIAbility {
  onWindowStageCreate(stage: window.WindowStage): void {
    // Let ArkUI reserve the system bars. The shared page fills only the safe area.
    stage.getMainWindow()
      .then(async (mainWindow: window.Window) => {
        await mainWindow.setWindowLayoutFullScreen(false);
        await mainWindow.setWindowSystemBarProperties({
          statusBarColor: '#050608', statusBarContentColor: '#FFFFFF',
          navigationBarColor: '#050608', navigationBarContentColor: '#FFFFFF'
        });
      })
      .catch(() => { /* Keep the system defaults if the device rejects custom colors. */ })
      .finally(() => { stage.loadContent('pages/Index'); });
  }
}
