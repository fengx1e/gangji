import { common, wantAgent } from '@kit.AbilityKit';
import { notificationManager } from '@kit.NotificationKit';

const TRAINING_ID: number = 3611;

// One local service notification. HarmonyOS may suspend timers, so show an
// absolute deadline even when it is possible to refresh the card at expiry.
export class WorkoutNotice {
  private context: common.UIAbilityContext;
  private warn: (message: string) => void;
  private queue: Promise<void> = Promise.resolve();
  private timer: number = -1;
  private generation: number = 0;
  private asked: boolean = false;
  private published: boolean = false;

  constructor(context: common.UIAbilityContext, warn: (message: string) => void) {
    this.context = context;
    this.warn = warn;
  }

  sync(done: number, total: number, until: number, start: boolean): void {
    clearTimeout(this.timer);
    const generation = ++this.generation;
    // Serialize updates so a slow permission dialog or publish cannot undo a later cancel.
    this.queue = this.queue.then(async () => {
      if (done < 0) {
        this.published = false;
        await notificationManager.cancel(TRAINING_ID).catch(() => {});
        return;
      }
      if (start) this.published = false;
      if (!await notificationManager.isNotificationEnabled()) {
        if (!start || this.asked) return;
        this.asked = true;
        try {
          await notificationManager.requestEnableNotification(this.context);
        } catch {
          this.warn('通知未开启，仍可正常训练。可在系统设置中允许来硬的通知。');
          return;
        }
      }
      if (generation !== this.generation) return;
      if (this.published) {
        const cards = await notificationManager.getActiveNotifications();
        // Respect a manual dismissal for the rest of this workout.
        if (!cards.some(card => card.id === TRAINING_ID)) return;
      }
      const agent = await wantAgent.getWantAgent({
        wants: [{ bundleName: this.context.abilityInfo.bundleName, abilityName: this.context.abilityInfo.name }],
        operationType: wantAgent.OperationType.START_ABILITY,
        requestCode: TRAINING_ID,
        wantAgentFlags: [wantAgent.WantAgentFlags.UPDATE_PRESENT_FLAG]
      });
      if (generation !== this.generation) return;
      const progress = total > 0 ? '已完成 ' + done + '/' + total + ' 组' : '已开始空白训练';
      const resting = until > Date.now();
      const detail = resting ? '休息至 ' + new Date(until).toTimeString().slice(0, 8) : '点击返回来硬的';
      await notificationManager.publish({
        id: TRAINING_ID,
        notificationSlotType: notificationManager.SlotType.SERVICE_INFORMATION,
        content: {
          notificationContentType: notificationManager.ContentType.NOTIFICATION_CONTENT_BASIC_TEXT,
          normal: { title: '来硬的 · 训练中', text: progress + '  ·  ' + detail }
        },
        wantAgent: agent,
        tapDismissed: false,
        isAlertOnce: true,
        autoDeletedTime: Date.now() + 24 * 60 * 60 * 1000
      });
      this.published = true;
      if (resting && generation === this.generation) {
        this.timer = setTimeout(() => {
          if (generation === this.generation) this.sync(done, total, 0, false);
        }, Math.max(0, until - Date.now()));
      }
    }).catch(() => {
      this.warn('训练通知更新失败，训练记录已保留');
    });
  }
}
