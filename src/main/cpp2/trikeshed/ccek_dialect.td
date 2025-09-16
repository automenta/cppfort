def Cpp2Dialect : Dialect {
  let name = "cpp2";
  let description = "Cpp2 dialect for orbit-based transpilation";
  let cppNamespace = "mlir::cpp2";
}

def OrbitOp : Op<Cpp2Dialect, "orbit"> {
  let arguments = (ins AnyType:$name, StringAttr:$kind);
  let results = (outs IndexType:$orbit_id);
  let assemblyFormat = "$name $kind : $orbit_id";
}

def StmtOp : Op<Cpp2Dialect, "stmt"> {
  let arguments = (ins AnyType:$verbatim, StringAttr:$kind);
  let results = (outs AnyType:$event);
  let assemblyFormat = "$verbatim $kind : $event";
}

def CloseOrbitOp : Op<Cpp2Dialect, "close_orbit"> {
  let arguments = (ins IndexType:$orbit_id);
  let results = (outs UnitType: $end);
  let assemblyFormat = "close $orbit_id : $end";
}

let cpp2_ops = [
  OrbitOp, StmtOp, CloseOrbitOp
];