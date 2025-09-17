// RUN: mlir-opt %s -ccek-lower | FileCheck %s

module {
  func.func @test_suspend() {
    %coro = ...  // Stub
    ccek.suspend %coro, 0 : i32
    return
  }
}

// CHECK-LABEL: func @test_suspend
// CHECK: llvm.call @llvm.coro.suspend
