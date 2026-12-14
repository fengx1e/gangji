export interface Face {
  tag:string; title:string; value:string; left:string; unit:string; right:string; main:string; foot:string;
  color:string; ink:string; running:boolean; linked:boolean;
}
export interface Watch {
  tick():void;
  receive(raw:string):void;
  tap(key:string):void;
}
export default function createWatch(raw:string, save:(data:string,done:(ok:boolean)=>void)=>void,
  transport:((frame:string)=>void)|null, render:(page:Face)=>void):Watch;
