; Count the number of set bits in a 16-bit word (popcount)
;
; CS 2210 Computer Organization
; STARTER CODE - REPLACE THIS LINE WITH YOUR NAME HERE
;
; The tests replace the line marked "@input R1" with other test values.
; Keep that marker on the line that loads R1, and keep that line above your
; code.
;
; Input:  R1 (16-bit value)
; Output: R2 (number of set bits, 0-16)
; Uses:   R0 (throwaway for AND / flag-setting), R3 (loop counter),
;         R4 (limit = 16), R5 (LSB mask), R6 (shift control)
;         R7 is reserved for the stack pointer
;
; Strategy: test LSB, shift right by 1, repeat 16 times.

    LOADI R1, #0x0F       ; test value (4 set bits)  @input R1
    LOADI R2, #0          ; count = 0
    ; complete the problem setup here
LOOP:
    ; complete loop
    BLT   LOOP            ; if counter < 16, continue
DONE:
    HALT
