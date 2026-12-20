; Add 1 five times. Result in R1 should be 5.
    LDI R1, 0
    LDI R2, 1
    LDI R3, 5
LOOP:
    ADD R1, R1, R2
    SUB R3, R3, R2
    LDI R4, 0
    CMP R3, R4
    JZ DONE
    JMP LOOP
DONE:
    HALT