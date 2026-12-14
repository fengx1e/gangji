export interface Slot { label:string; type:string; first:number }
export interface Size { screenWidth:number; screenHeight:number }
export function detectForm(info:Size):string;
export interface Face {
  kind:string; meta:string; status:string; weight:string; count:string; detail:string; next:string; percent:number;
  card:string; edge:string; btn:string; track:string; badge:string; danger:string; slots:Slot[];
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
