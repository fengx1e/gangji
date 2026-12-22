// 来硬的训练的日期使用账户的 Asia/Shanghai 时区。对应用发布以来的日期，上海为 UTC+08:00。
const OFFSET = 8 * 60 * 60 * 1000;

class ShanghaiDate extends Date {
  constructor(...args) {
    super(args.length > 1 ? Date.UTC(...args) - OFFSET : args.length ? args[0] : Date.now());
  }

  shifted() { return new Date(this.getTime() + OFFSET); }
  getFullYear() { return this.shifted().getUTCFullYear(); }
  getMonth() { return this.shifted().getUTCMonth(); }
  getDate() { return this.shifted().getUTCDate(); }
  getDay() { return this.shifted().getUTCDay(); }
  getHours() { return this.shifted().getUTCHours(); }
  getMinutes() { return this.shifted().getUTCMinutes(); }
  setFullYear(...args) { return this.setTime(this.shifted().setUTCFullYear(...args) - OFFSET); }
  setDate(...args) { return this.setTime(this.shifted().setUTCDate(...args) - OFFSET); }
  setHours(...args) { return this.setTime(this.shifted().setUTCHours(...args) - OFFSET); }
}
