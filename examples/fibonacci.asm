; Fibonacci: 0, 1, 1, 2, 3, 5, 8, 13
; After the loop, R2 should be 13.
    LDI R1, 0
    LDI R2, 1
    LDI R3, 6
    LDI R4, 1
LOOP:
    ADD R5, R1, R2
    MOV R1, R2
    MOV R2, R5
    SUB R3, R3, R4
    LDI R6, 0
    CMP R3, R6
    JZ DONE
    JMP LOOP
DONE:
    HALT