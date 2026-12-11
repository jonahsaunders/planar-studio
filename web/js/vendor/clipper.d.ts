// Public subset used by the obstacle router, in integer micrometres.
type Point = {X:number,Y:number}
type Path = Point[]
declare class PolygonClipper {
  static Area(path:Path):number
  static SimplifyPolygon(path:Path,fill:number):Path[]
  static PointInPolygon(point:Point,path:Path):number
  AddPaths(paths:Path[],type:number,closed:boolean):void
  Execute(type:number,out:Path[],subject:number,clip:number):void
}
declare class Offset {
  constructor(limit:number,tolerance:number)
  AddPaths(paths:Path[],join:number,end:number):void
  Execute(out:Path[],delta:number):void
}
declare const lib:{
  Clipper:typeof PolygonClipper,ClipperOffset:typeof Offset,
  JoinType:{jtRound:number},EndType:{etClosedPolygon:number},
  PolyType:{ptSubject:number,ptClip:number},ClipType:{ctDifference:number},
  PolyFillType:{pftNonZero:number}
}
export default lib
