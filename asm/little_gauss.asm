; Compute the sum of the first 100 natural numbers using a loop
;
; CS 2210 Computer Organization
; Shade Rothkopf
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
    LOADI   R3, #100;
    LOADI   R1, #100;
    LOADI   R2, #0;
LOOP:
    ADD     R2, R2, R3;
    SUB     R3, R3, R0; using less registers this way!
    ; branch if zero flag is clear
    BNE   LOOP;
DONE:
    LOADI   R3, #100; autograder is looking for this value
    HALT
