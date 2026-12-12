; Count the number of set bits in a 16-bit word (popcount)
;
; CS 2210 Computer Organization
; Shade Rothkopf, Deirdre Kaniewski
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
    LOADI R3, #0;   counter
    LOADI R4, #16;  limit
    LOADI R5, #1;   LSB mask
    MOV R6, #0x8001; R6 = -1
 
LOOP:
    LOADI R0, #1;   throwaway for AND / flag-setting
    ADDI R3, R3, #1;   i++

    AND R5, R1, R0;    R5 = value & 1

    ADD R2, R2, R5;    R2 += R5

    SHFT R1, R1, R6;   shift value >>
    
    SUB R0, R4, R3;    i - limit
    
    BNE   LOOP            ; if counter < 16, continue
DONE:
    HALT
