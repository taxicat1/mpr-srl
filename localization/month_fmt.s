.cpu arm946e-s
.syntax unified
.text

.thumb
.balign 4
month_fmt:
	push  {r1, r2, r4, r5, r6, lr}
	movs  r5, r0 // StringTemplate* template
	
	// Check DP flag
	ldr   r2, =0x02137688
	ldr   r2, [r2]
	cmp   r2, #0
	beq   use_plat_month_names
	ldr   r2, =0x016C // DP bank
	b     make_month_string
use_plat_month_names:
	ldr   r2, =0x019E // Pt bank
	
make_month_string:
	// Function call: MessageLoader_Init(1, 0x1A, bank, heap)
	movs  r0, #1
	movs  r1, #0x1A
	ldr   r3, [r5, #4]
	bl    0x020078A4
	movs  r4, r0
	
	// Validate the month: it can be out-of-bounds in cases
	// It is passed in as 1-12, and we subtract one to get the index, so it needs to be 0-11
	ldr   r1, [sp, #4]
	subs  r1, r1, #1
	cmp   r1, #12
	blo   month_ok
	movs  r1, #0
month_ok:
	
	// Function call: MessageLoader_GetString(loader, month - 1, template_buf)
	ldr   r2, [r5, #0xC]
	bl    0x02007958
	
	// Function call: SetStringTemplateArg(template, idx, template_buf, NULL)
	movs  r0, r5
	ldr   r1, [sp]
	ldr   r2, [r5, #0xC]
	movs  r3, #0
	bl    0x02007BAC
	
	// Function call: MessageLoader_Free(loader)
	movs  r0, r4
	bl    0x02007930
	
	pop   {r1, r2, r4, r5, r6, pc}
