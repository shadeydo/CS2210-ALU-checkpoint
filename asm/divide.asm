; Integer division via repeated subtraction
;
; CS 2210 Computer Organization
; Shade Rothkopf, Deirdre Kaniewski
;
; The tests change the numbers in the two "LOADI" lines below. Keep those
; lines in this form (LOADI, not MOV), and keep them above your code.
;
; Computes the quotient and remainder of a / b
; by repeatedly subtracting b from a.
; Assumes a >= 0, b > 0.
;
; Input:  R1 (a, dividend), R2 (b, divisor, positive)
; Output: R3 (quotient a / b), R4 (remainder a % b)
; Uses:   R5 (throwaway for flag-setting)

    LOADI R1, #17         ; a (test value)
    LOADI R2, #5          ; b (test value)
    LOADI R3, #0          ; quotient = 0
    MOV   R4, R1          ; remainder = a
    LOADI R5, #1
LOOP:
    ; complete the loop here
    ; increment r3
    ADDI R3, R3, #1

    SUB R1, R1, R2 ; dividend -= divisor
    BGE LOOP       ; break if R1 is negative
DONE:
    ADD R4, R1, R2 ; add back to get remainder
    SUB R3, R3, R5 ; not proud of this but it works
    HALT
