; cc65 C runtime entry points in relocated WRAM ($723A-$79E7, segment ram_723a).
; Shared by every loader segment so calls show runtime names. Each equate needs an
; inline ";" comment (da65 ASMINC requirement).
; Names are the cc65 symbols with a cc65_ prefix, from exact code matches against
; libsrc/runtime (R15). The runtime is cc65 2.10; see docs/firmware.md.
; TOS = top of the C parameter stack, AX = 16-bit A/X pair, EAX = sreg:X:A.

cc65_tosaddax   = $723C ; TOS + AX (16-bit)
cc65_addeqysp   = $7256 ; Add AX to stack word at (sp),Y; return result
cc65_addysp1    = $7265 ; Drop Y+1 bytes from C stack
cc65_addysp     = $7266 ; Drop Y bytes from C stack
cc65_aslax1     = $7273 ; AX << 1
cc65_aslax2     = $727B ; AX << 2
cc65_aslax3     = $7286 ; AX << 3
cc65_aslax4     = $7294 ; AX << 4
cc65_asleax1    = $72A5 ; EAX << 1
cc65_asleax2    = $72B1 ; EAX << 2
cc65_asrax1     = $72C4 ; AX >> 1 (signed)
cc65_axulong    = $72CE ; Zero-extend AX to EAX
cc65_axlong     = $72D5 ; Sign-extend AX to EAX
cc65_bnegax     = $72E0 ; Logical NOT of AX
cc65_callmain   = $72EE ; Push argc/argv and JMP ldr_main ($D76B)
cc65_initlib    = $7305 ; Run constructor table
cc65_donelib    = $730E ; Run destructor table
cc65_decax1     = $733D ; AX - 1
cc65_decax2     = $7344 ; AX - 2
cc65_decax4     = $734B ; AX - 4
cc65_decsp2     = $7352 ; Reserve 2 bytes on C stack
cc65_decsp4     = $735F ; Reserve 4 bytes on C stack
cc65_decsp6     = $736C ; Reserve 6 bytes on C stack
cc65_decsp8     = $7379 ; Reserve 8 bytes on C stack
cc65_enter      = $7386 ; Push argument size Y (variadic or cdecl entry)
cc65_toseqax    = $7398 ; TOS == AX
cc65_tosgea0    = $73A0 ; TOS >= A (signed)
cc65_tosgeax    = $73A2 ; TOS >= AX (signed)
cc65_tosgtax    = $73AC ; TOS > AX (signed)
cc65_tosicmp    = $73B2 ; Compare TOS with AX (16-bit signed)
cc65_incax1     = $73DE ; AX + 1
cc65_incax8     = $73E5 ; AX + 8
cc65_incaxy     = $73EC ; AX + Y
cc65_popax      = $73F5 ; Pop AX
cc65_incsp2     = $73FD ; Drop 2 bytes from C stack
cc65_incsp4     = $740B ; Drop 4 bytes from C stack
cc65_incsp6     = $7410 ; Drop 6 bytes from C stack
cc65_incsp8     = $7415 ; Drop 8 bytes from C stack
cc65_tosaddeax  = $741A ; TOS + EAX (32-bit)
cc65_laddeqysp  = $743B ; Add EAX to stack long at (sp),Y; return result
cc65_tosandeax  = $745C ; TOS & EAX (32-bit)
cc65_bnegeax    = $747A ; Logical NOT of EAX
cc65_toslcmp    = $748B ; Compare TOS with EAX (32-bit)
cc65_ldauidx    = $74C6 ; Load unsigned byte at AX + Y
cc65_ldaxidx    = $74D1 ; Load word at AX + Y - 1
cc65_ldaxysp    = $74DE ; Load stack word at (sp),Y - 1
cc65_ldeaxidx   = $74E7 ; Load long at AX + Y - 3
cc65_ldeaxysp   = $74FE ; Load stack long at (sp),Y - 3
cc65_deceaxy    = $750F ; EAX - Y
cc65_leaasp     = $7529 ; Address of stack slot A (sp + A)
cc65_leavey     = $753C ; Drop Y bytes and saved frame
cc65_leave      = $753F ; Drop frame pushed by enter
cc65_toseqeax   = $754F ; TOS == EAX (32-bit)
cc65_inceaxy    = $7555 ; EAX + Y
cc65_tosumuleax = $7566 ; TOS * EAX (32-bit; alias tosmuleax)
cc65_tosneeax   = $75BC ; TOS != EAX (32-bit)
cc65_pusheax    = $75C8 ; Push EAX
cc65_saveeax    = $75E0 ; Save EAX in regsave
cc65_resteax    = $75EF ; Restore EAX from regsave
cc65_tosasleax  = $75FC ; TOS << EAX (32-bit; alias tosshleax)
cc65_tosasreax  = $7663 ; TOS >> EAX (32-bit signed)
cc65_tosshreax  = $76B7 ; TOS >> EAX (32-bit unsigned)
cc65_getlhs     = $7700 ; lshr helper: pop TOS into ptr1/ptr2
cc65_checkovf   = $771A ; lshr helper: carry set if shift count >= 32
cc65_tossubeax  = $7728 ; TOS - EAX (32-bit)
cc65_toslta0    = $774B ; TOS < A (signed)
cc65_tosltax    = $774D ; TOS < AX (signed)
cc65_tosudiveax = $7753 ; TOS / EAX (32-bit unsigned)
cc65_getlop     = $775E ; Load 32-bit divide operands
cc65_udiv32     = $7782 ; 32-bit unsigned divide core
cc65_tosugteax  = $77C7 ; TOS > EAX (32-bit unsigned)
cc65_tosuleeax  = $77CD ; TOS <= EAX (32-bit unsigned)
cc65_tosulteax  = $77D3 ; TOS < EAX (32-bit unsigned)
cc65_tosumodeax = $77D9 ; TOS % EAX (32-bit unsigned)
cc65_boolne     = $77EC ; A = 1 if flags say !=
cc65_booleq     = $77F2 ; A = 1 if flags say ==
cc65_boollt     = $77FA ; A = 1 if flags say < (signed)
cc65_boolgt     = $7800 ; A = 1 if flags say > (signed)
cc65_boolge     = $7802 ; A = 1 if flags say >= (signed)
cc65_boolule    = $7808 ; A = 1 if flags say <= (unsigned)
cc65_boolult    = $780A ; A = 1 if flags say < (unsigned)
cc65_boolugt    = $7810 ; A = 1 if flags say > (unsigned)
cc65_tosneax    = $7821 ; TOS != AX
cc65_popsreg    = $7827 ; Pop word into sreg
cc65_push1      = $7837 ; Push word 1
cc65_pusha      = $7840 ; Push byte A
cc65_pusha0     = $7854 ; Push A as word
cc65_pushax     = $7856 ; Push AX
cc65_return0    = $786C ; Return AX = 0
cc65_tosaslax   = $7872 ; TOS << AX (alias tosshlax)
cc65_tosasrax   = $78A8 ; TOS >> AX (signed)
cc65_tosshrax   = $78E9 ; TOS >> AX (unsigned)
cc65_staspidx   = $7913 ; Store byte through pointer popped from C stack
cc65_staxysp    = $792B ; Store AX in stack slot (sp),Y
cc65_steaxysp   = $7936 ; Store EAX in stack slot (sp),Y
cc65_steaxspidx = $7949 ; Store EAX through pointer popped from C stack
cc65_tossubax   = $7971 ; TOS - AX
cc65_subeqysp   = $7986 ; Subtract AX from stack word at (sp),Y
cc65_subysp     = $7999 ; Reserve Y bytes on C stack
cc65_tosulong   = $79A6 ; Zero-extend TOS to 32 bits
cc65_toslong    = $79C4 ; Sign-extend TOS to 32 bits
cc65_tosugtax   = $79E2 ; TOS > AX (unsigned)
