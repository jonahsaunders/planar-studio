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
