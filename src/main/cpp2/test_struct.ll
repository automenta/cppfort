; ModuleID = 'cpp2_module'
source_filename = "cpp2_module"

@.str = private constant [6 x i8] c"Sum: \00"
@.str.1 = private constant [12 x i8] c", Product: \00"

declare i32 @printf(ptr, ...)

declare i32 @puts(ptr)

define i32 @add(i32 %x, i32 %y) {
entry:
  %addtmp = add i32 %x, %y
  ret i32 %addtmp
}

define i32 @multiply(i32 %a, i32 %b) {
entry:
  %result = alloca i32, align 4
  %multmp = mul i32 %a, %b
  store i32 %multmp, ptr %result, align 4
  %result1 = load i32, ptr %result, align 4
  ret i32 %result1
}

define i32 @main() {
entry:
  %sum = alloca i32, align 4
  %calltmp = call i32 @add(i32 5, i32 3)
  store i32 %calltmp, ptr %sum, align 4
  %product = alloca i32, align 4
  %calltmp1 = call i32 @multiply(i32 4, i32 2)
  store i32 %calltmp1, ptr %product, align 4
  %sum2 = load i32, ptr %sum, align 4
  %product3 = load i32, ptr %product, align 4
  ret i32 0
}
