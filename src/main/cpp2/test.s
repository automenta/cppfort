	.build_version macos, 15, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_add                            ; -- Begin function add
	.p2align	2
_add:                                   ; @add
	.cfi_startproc
; %bb.0:                                ; %entry
	add	w0, w0, w1
	ret
	.cfi_endproc
                                        ; -- End function
	.globl	_multiply                       ; -- Begin function multiply
	.p2align	2
_multiply:                              ; @multiply
	.cfi_startproc
; %bb.0:                                ; %entry
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	mul	w8, w0, w1
	str	w8, [sp, #12]
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
	.globl	_main                           ; -- Begin function main
	.p2align	2
_main:                                  ; @main
	.cfi_startproc
; %bb.0:                                ; %entry
	sub	sp, sp, #32
	stp	x29, x30, [sp, #16]             ; 16-byte Folded Spill
	.cfi_def_cfa_offset 32
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	mov	w0, #5                          ; =0x5
	mov	w1, #3                          ; =0x3
	bl	_add
	str	w0, [sp, #12]
	mov	w0, #4                          ; =0x4
	mov	w1, #2                          ; =0x2
	bl	_multiply
	str	w0, [sp, #8]
	mov	w0, wzr
	ldp	x29, x30, [sp, #16]             ; 16-byte Folded Reload
	add	sp, sp, #32
	ret
	.cfi_endproc
                                        ; -- End function
	.section	__TEXT,__const
l_.str:                                 ; @.str
	.asciz	"Sum: "

l_.str.1:                               ; @.str.1
	.asciz	", Product: "

.subsections_via_symbols
