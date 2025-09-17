// RUN: mlir-opt %s -ccek-lower | FileCheck %s

func.func @test_suspend() -> i1 {
  %coro = ...  // Stub coroutine handle
  %suspend = ccek.suspend %coro : !ccek.coroutine
  return %suspend : i1
}

// CHECK-LABEL: func @test_suspend
// CHECK: llvm.call @llvm.coro.suspend
