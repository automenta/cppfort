// RUN: ccek-opt %s | FileCheck %s

module {
  func.func @mcp_context() -> i32 {
    %c0 = arith.constant 0 : i1
    %orbit = ccek.orbit "mcp" "get_context" "scan_file" "L5" "" {num_params = 2 : i32, pos = 10 : i64} : () -> ()
    %suspend = ccek.suspend %c0, %c0 : i1, i1
    ccek.await %suspend : i1
    ccek.isam_append "mcp_context"
    return %c0 : i1
  }
}

// CHECK: func @mcp_context
// CHECK: llvm.coro.suspend
// CHECK: async.await
// CHECK: llvm.call @isam_append
