; Recursive factorial, with a nested multiplication subroutine
;
; CS 2210 Computer Organization
; Shade Rothkopf, Deirdre Kaniewski
;
; Each level of recursion uses two stack words: the return address and the
; one-word frame in which FACT saves its n. The stack must be balanced when
; the program halts. See STACK_FRAMES.md.
;
; The tests replace the line marked "@input R1" with other test values. Keep
; that marker on the line that loads R1, and keep that line above your code.
;
; Input:  R1 (n, 0..8)
; Output: R2 (n!)
; Uses:   R3 (throwaway for flag-setting; addend in MULT)
;         R7 is reserved for the stack pointer
;
; FACT convention: argument in R1; result in R2. FACT and MULT clobber R1 and R3.
; MULT convention: R2 = R1 * R2 (R1 non-negative).

    LOADI R1, #5          ; n (example)  @input R1
    CALL  FACT
    HALT

FACT:
    ; if n == 0, set R2 = 1 and return
    LOADI R3, #0
    SUB R3, R1, R3 
    BEQ FACT_BASE_CASE

    ; otherwise:
    ;   allocate a one-word frame and save n in it
    ADDI  R7, R7, #-1      
    STORE R1, [R7 + #0]
    ADDI  R1, R1, #-1 
    ;   call FACT with n - 1, so R2 = (n - 1)!
    LOADI R3, #1
    CALL FACT
    ;   restore n from the frame and free the frame
    LOAD  R1, [R7+ #0]
    ADDI  R7, R7, #1
    ;   call MULT, so R2 = n * (n - 1)!
    CALL MULT
    ;   return
    RET

MULT:
    MOV   R3, R2          ; addend
    LOADI R2, #0          ; product = 0
    ADDI  R1, R1, #0      ; sets Z if multiplier == 0
    BEQ   MULT_DONE
MULT_LOOP:
    ADD   R2, R2, R3      ; product += addend
    ADDI  R1, R1, #-1     ; multiplier--
    BNE   MULT_LOOP
MULT_DONE:
    RET
FACT_BASE_CASE:
    LOADI R2, #1
    RET