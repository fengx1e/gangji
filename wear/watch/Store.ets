import { fileIo as fs } from '@kit.CoreFileKit';

export function readCache(path:string): string {
  try { return fs.accessSync(path) ? fs.readTextSync(path) || 'invalid' : ''; }
  catch (_) { return 'invalid'; }
}

export function writeCache(path:string,raw:string): boolean {
  const temp = path + '.tmp';
  try {
    const file = fs.openSync(temp, fs.OpenMode.READ_WRITE | fs.OpenMode.CREATE | fs.OpenMode.TRUNC);
    try {
      fs.writeSync(file.fd, raw);
      fs.fsyncSync(file.fd);
    } finally { fs.closeSync(file); }
    if (fs.readTextSync(temp) !== raw) return false;
    fs.renameSync(temp,path);
    return true;
  } catch (_) { return false; }
}
