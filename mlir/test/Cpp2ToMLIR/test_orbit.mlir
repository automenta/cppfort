module {
  func.func @test_orbit() {
    ccek.orbit "open" ( "main" : i32 ) {
      ccek.suspend %0 : i1
    } "test" : "L1"
    return
  }
}

// RUN: ccek-opt %s -ccek-lower | FileCheck %s --check-prefix=LLVM
// LLVM: llvm.call @log_orbit
