module {
  func.func @test_orbit() {
    ccek.orbit "open" ( "main" : i32 ) {
      ccek.suspend %0 : i1
    } "test" : "L1"
    return
  }

  func.func @test_orbit(%file: !llvm.ptr, %pos: i64) -> !llvm.array<100 x ccek.event> {
    %events = ccek.orbit_scan %file, %pos : !llvm.ptr, i64 -> !llvm.array<100 x ccek.event>
    return %events
  }
}

// RUN: ccek-opt %s -ccek-lower | FileCheck %s --check-prefix=LLVM
// LLVM: llvm.call @log_orbit
// RUN: ccek-opt %s | FileCheck %s
// CHECK: func.call @orbit_scan_func
