; Find the maximum value in an integer array stored in memory
;
; CS 2210 Computer Organization
; Shade Rothkopf, Deirdre Kaniewski
;
; The tests change the number in the line below that loads R2 to try other
; values of N. Keep that line in this form, and keep it above
; your code. N is at least 1.
;
; Stores values 1, 2, ..., N to memory[0..N-1], then finds
; the maximum using LOAD in a loop. Result (max) is left in R3.
;
; Input:  R2 (N, number of elements)
; Output: R3 (maximum value)
; Uses:   R0 (base address), R1 (current element), R4 (loop counter),
;         R5 (throwaway for flag-setting), R6 (memory address)

; Initial values stored in registers

    LOADI R0, #0          ; base address
    LOADI R1, #1          ; first value = 1
    LOADI R2, #8          ; N = 8
    LOADI R4, #0          ; counter = 0
    MOV   R6, R0          ; store address = base

SETUP:
    ; Here we add consecutive natural numbers into consecutive
    ; memory addresses in a loop.
    STORE R1, [R6 + #0]   ; M[R6] = value
    ; Complete loop body here
    ADDI R1, R1, #1

    ADDI R4, R4, #1
    ADDI R6, R6, #1

    SUB R5, R4, R2
    BLT   SETUP           ; if counter < N, continue


    ; reset counter
    LOADI R4, #0

    ; reset address to base
    MOV R6, R0


    LOAD  R3, [R6 + #0]   ; max = M[0]  (seed with first element)
    ; advance past first element (just increment)
    LOADI R4, #1          ; counter = 1  (first element already processed)

; Complete the loop which finds the largest value and stores
; the result in R3. Do this work in the loop. Even though we
; know the largest value, show that you can write the assembly
; code to do this. 

   
FIND:
    
    SUB R5, R4, R2
    BGE DONE

    ADDI R4, R4, #1

    ADDI  R6, R6, #1 ; increment to next address
    LOAD R1, [R6+#0]


    SUB R5, R3, R1
    BGE FIND
    MOV R3, R1
    CALL FIND
    
DONE:
    HALT
