// RUN: mlir-opt %s -ccek-lower | FileCheck %s

func.func @test_suspend() -> i1 {
  %coro = ...  // Stub coroutine handle
  %suspend = ccek.suspend %coro : !ccek.coroutine
  return %suspend : i1
}

// CHECK-LABEL: func @test_suspend
// CHECK: llvm.call @llvm.coro.suspend

// Existing or new: Test co_await/co_yield lowering
module {
  func.func @test_coro() {
    %awaitable = ...  // Stub
    %token = ccek.co_await %awaitable : !any -> token
    ccek.co_yield %value : !i32 -> token
    return
  }

  // Expected after lowering
  // async.await %awaitable : !any -> !i32
  // async.yield %value : !i32
}

// RUN: ccek-opt %s | FileCheck %s
// CHECK: async.await
// CHECK: async.yield
