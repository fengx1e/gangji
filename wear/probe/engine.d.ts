export interface Probe {
  label():string;
  reset():void;
  adjust():void;
  receive(raw:string):string;
  snapshot():string;
}
export function createProbe(raw:string, persist:(data:string)=>boolean):Probe;
