; Compute the sum of the first 100 natural numbers using a loop
;
; CS 2210 Computer Organization
; STARTER CODE - REPLACE THIS LINE WITH YOUR NAME HERE
;
; The tests check every register when the program halts: R0 = 1, R1 = 100,
; R2 = 5050, R3 = 100, R4 to R6 = 0, and R7 (SP) untouched.
;
; Input:  R3 (upper limit N)
; Output: R2 (sum of 1 + 2 + ... + N)
; Uses:   R0 (constant 1), R1 (counter), R4 (throwaway for flag-setting)

START:
    LOADI   R0, #1        ; constant 1
    ; three more LOADI here
LOOP:
    ; complete loop here
DONE:
    HALT
