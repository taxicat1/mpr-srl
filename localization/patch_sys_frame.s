patch_sys_frame:
	push {r0, r1, r2, r3}
	adr r0, storage
	
	// Save LR in storage
	mov r1, lr
	str r1, [r0]
	
	// Get DP and Pt tables
	ldr r2, dp_tbl
	ldr r3, plat_tbl
	
	// Save Pt string in storage
	ldr r1, [r3]
	str r1, [r0, #4]
	
	// copy DP string into Pt table
	ldr r1, [r2]
	str r1, [r3]
	
	// Restore registers/stack
	pop {r0, r1, r2, r3}
	
	// Call func
	bl 0x020088CC
	// No return, we can use r0
	
	// Get Pt table again
	ldr r2, plat_tbl
	
	// Restore Pt string
	ldr r1, original_plat_str
	str r1, [r2]
	
	// Return to lr from storage
	ldr r0, outer_lr
	bx r0
	
dp_tbl:
	.word 0x02067EE0+(0x26*4)

plat_tbl:
	.word 0x02068128+(0x26*4)
	
storage:
outer_lr:
	.word 0
original_plat_str:
	.word 0
