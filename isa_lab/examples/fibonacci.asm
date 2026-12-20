; Start with 0 and 1, then advance six times.
; RAM[20] = 8, RAM[21] = 13
    LDI R1, 0
    LDI R2, 1
    LDI R3, 6
    LDI R4, 1

NEXT:
    ADD R5, R1, R2
    MOV R1, R2
    MOV R2, R5
    SUB R3, R3, R4
    CMP R3, R0
    JZ DONE
    JMP NEXT

DONE:
    STORE R1, 20
    STORE R2, 21
    HALT
