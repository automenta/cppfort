// RUN: ccek-opt %s -ccek-lower | FileCheck %s

module {
  func.func @test_suspend() {
    %coro = "test.coro"() : () -> i64
    %idx = constant 0 : i32
    %susp = ccek.suspend %coro, %idx : i64, i32 -> i1
    return
  }

  func.func @test_orbit() {
    %kind = constant "semantic_step" : !llvm.ptr<i8>
    %name = constant "Define Adjacency" : !llvm.ptr<i8>
    %num = constant 1 : i32
    %verb = constant "graph distance" : !llvm.ptr<i8>
    %level = constant "L4" : !llvm.ptr<i8>
    %parent = constant "" : !llvm.ptr<i8>
    ccek.orbit %kind, %name, %num, %verb, %level, %parent { } : !llvm.ptr<i8>, !llvm.ptr<i8>, i32, !llvm.ptr<i8>, !llvm.ptr<i8>, !llvm.ptr<i8>
    return
  }

  func.func @test_sheath() {
    %cluster = ccek.adjacency_cluster %0 : i32 {  // Assume %0
      ccek.orbit "semantic_step", "Phase1" , 1, "prep", "L4", "" { }
      ccek.orbit "semantic_step", "Phase2" , 1, "analyze", "L4", "" { }
    }
    return
  }
}

// CHECK-LABEL: func @test_suspend
// CHECK: llvm.coro.suspend

// CHECK-LABEL: func @test_orbit
// CHECK: llvm.call @log_orbit

// CHECK-LABEL: func @test_sheath
// CHECK: ccek.suspend
// CHECK-SAME: chain
// CHECK: ccek.await