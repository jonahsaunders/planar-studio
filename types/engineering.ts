/** Public dimensions at the JS engine boundary. All lengths are mm. */
export type Point = [number, number]
export interface Track { layer: string; width: number; pts: Point[]; net?: string | null }
export interface Via { x: number; y: number; diameter: number; drill: number }
export interface Artwork {
  tracks: Track[]
  vias: Via[]
  pads: Array<{ x:number; y:number; w:number; h:number; layer:string }>
  arcs: Array<{ start:Point; mid:Point; end:Point; width:number }>
  outline: Array<{ pts:Point[] }>
}
export interface CopperLayer { name:string; centerHeightMm:number; thicknessMm:number }
export interface ResolvedStack { signal:string; reference:string; t:number; h:number; referenceT:number; source:string }
export interface LossInput { art:Artwork; analysis:{ Ploss:number; Rdc:number; viaR:number } }
export interface SweepPoint { f:number; zRe:number; zIm:number }
export interface Grid { n:number; watts:number[]; stepMm:number; x0:number; yTop:number; viaWatts:number; totalWatts:number; maxCellWatts:number }
export interface FilterSolver {
  rfStack: ResolvedStack | null
  art: Artwork
  response: { freqs:number[]; s21db:number[]; s11db:number[] }
}

export interface Filaments {
  n:number
  mx:Float64Array
  my:Float64Array
  mz:Float64Array
  dx:Float64Array
  dy:Float64Array
  dz:Float64Array
}
export type NeumannSum = (a:Filaments,b:Filaments|null,g2:number)=>number
export interface RustKernel {
  buffer(): number
  memory: WebAssembly.Memory
  integral(n:number,m:number,g2:number):number
}
export interface GeometryV1 {
  version: 1
  thickness: number
  layers: Array<{name:string;z:number;t:number}>
  tracks: Array<Track & {name:string;z:number;t:number}>
  vias: Via[]
  pads: Artwork['pads']
  outline: Artwork['outline']
}
export interface Workspace<C, R extends {art:Artwork}> {
  id:string
  title:string
  defaults():C
  compute(c:C,env?:{board?:{copperLayers:CopperLayer[]}|null;name?:string},opt?:{quick?:boolean}):R
  handles(c:C,r:R,api:unknown):unknown[]
  layerList(c:C,r:R):[string,string][]
  rail(panel:unknown,api:unknown):void
  charts(c:C,r:R):unknown[]
  tiles(c:C,r:R):unknown[]
  spec(c:C,r:R):unknown[]
  status(c:C,r:R):{summary:string}
  notes(c:C,r:R):unknown[]
}
