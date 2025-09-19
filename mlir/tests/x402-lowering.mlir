// RUN: ccek-opt %s | FileCheck %s

module {
  func.func @x402_handler() -> i32 {
    %c0 = arith.constant 0 : i1
    %orbit = ccek.orbit "x402" "payment_verify" "process_req" "L5" "" {num_params = 1 : i32, pos = 0 : i64} : () -> ()
    ccek.isam_append "x402_event"
    ccek.merkle_build
    return %c0 : i1
  }
}

// CHECK: func @x402_handler
// CHECK: llvm.call @log_orbit
// CHECK: llvm.call @isam_append
// CHECK: llvm.call @merkle_build
