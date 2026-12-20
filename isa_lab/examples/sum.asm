; Sum 5 + 4 + 3 + 2 + 1 = 15
    LDI R1, 0
    LDI R2, 5
    LDI R3, 1

LOOP:
    ADD R1, R1, R2
    SUB R2, R2, R3
    JZ DONE
    JMP LOOP

DONE:
    STORE R1, 10
    LOAD R4, 10
    HALT
