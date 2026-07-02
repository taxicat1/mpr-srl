## Preliminary

The base SRL can easily be extracted from the My Pokemon Ranch Platinum update Japanese WAD file. Using [showmiiwads](https://github.com/WiiDatabase/showmiiwads-mod), the WAD file can be unpacked, at which point the SRL is contained in `00000006.app`, following a u8 archive header. A hex editor can remove this, such that the file starts with `POKEMON D`.

As the SRL is a multiboot rom, it doesn't have any NitroFS or overlays to deal with. It only has a header, ARM9 binary, and ARM7 binary. We don't really care about the header, although we have to fill in the metadata about the ARM9/ARM7 there and a correct checksum, and the ARM7 does boilerplate stuff and we don't care about that either. The ARM9 contains everything we care about.

"arm9.bin" can be extracted from the SRL with any number of tools. The first problem is that it is compressed using Nitro SDK's standard compression. We have to decompress it, make our changes, and then recompress it, and also fill in the correct compression parameters in the module params, and then pack it back into the SRL file.

To get a *decompressed* copy of the ARM9 binary, download [EveryFileExplorer](github.com/PabloMK7/EveryFileExplorer/releases/).
From there you can open the SRL and select "Export decompressed".

Another problem is re-compressing it before getting it back in the SRL. I don't know of any tools to do this, besides Nitro SDK's own compstatic. This is normally only available from leaks, but it's actually been decompiled and [can be downloaded from the pokeheartgold repo](https://github.com/pret/pokeheartgold/tree/master/tools/compstatic).

Once you have that, there are some extra things to do first.

One, add a footer back onto the ARM9 binary after it was exported with EveryFileExplorer. Open it in a hex editor, and append three little-endian 32-bit values to the end:

- Magic number (`0xDEC00621` / `21 06 C0 DE`)
- Offset of the ARM9's module params (`0x00000BF0` / `F0 0B 00 00`)
- Zero (`0x00000000` / `00 00 00 00`)

Next, in addition to the uncompressed ARM9 binary, we need an extra definition file. The contents of the definition file are four little-endian 32-bit values:

- ARM9 RAM start (`0x02000000` / `00 00 00 02`)
- ARM9 entry point (`0x02000850` / `50 08 00 02`)
- Offset of footer (size of ARM9.bin before adding the footer)
- Address of autoload callback (`0x02000AFC` / `FC 0A 00 02`)

Once you have this, you can run compstatic:

```
compstatic -9 srl_arm9_decompressed.bin srl_arm9_compression_defs.bin
```

and it will properly re-compress it. Then you can open it in a hex editor again and delete the footer, and it should be a perfect match for the original compressed ARM9 binary. Note that after we make any changes to it, it will compress differently, and therefore its size will change.

If you want to modify any of this process then I assume you know what you are doing.

Once the ARM9 is patched and recompressed, any number of tools like TinkeDSi or ndstool can pack it back together.

## Actually patching it

There are two problems that outright prevent the SRL from working with English Platinum, and then after those are fixed we can deal with small polish and localizing the Japanese.

### CRC issue

The game opens various NitroFS files and CRCs them to verify which version it's running on.

These are, in the ARM9:

- `+0x110C`: File size of the D/P title screen graphic. Change `0x00006040` to `0x00008040`
- `+0x1110`: CRC of the "Pokemon Diamond" logo graphic. Change `0x0000AF4F` to `0x0000BC41`
- `+0x1114`: CRC of the "Pokemon Pearl" logo graphic. Change `0x0000A5C6` to `0x0000F174`
- `+0x1118`: CRC of part of Platinum's screen edge graphics. Change `0x0000CD2B` to `0x00003392`

### msgdata issue

Second, the msgdata issue. "msgdata/msg.narc" and "msgdata/pl_msg.narc" are text templates used for all of the text rendering. The NARC file is basically a glorified zip file, containing hundreds of other files we will call banks. Each bank then has any number of text entries in it, from fewer than 10 to hundreds. To look up a string to display on the screen, you need to know the bank number and then the entry number. The entry numbers are identical across the localizations, but the bank numbers are *not*. This makes the game immediately crash when it tries to pull garbage text. So we have to fix it.

In order to make the SRL work for both DP and Platinum, they actually implemented a system to deal with this. When a bank lookup is performed, if the bank number is greater than `0x1000`, it will subtract `0x1001` and then use the difference to look up which bank to actually use from a global table. There are two tables, one for DP and one for Platinum, which are selected from via the initial game identification process that it runs which includes the CRC checks.

The DP table is at `+0x69DE8`, and contains 32 16-bit entries. The Platinum table immediately follows it with the same length.

The DP table is normally:

```
0x0005 0x0006 0x000B 0x000D 0x000E 0x00BD 0x00C4 0x00CC
0x013F 0x0142 0x0154 0x0155 0x0156 0x0157 0x0161 0x0164
0x016B 0x0170 0x0176 0x0177 0x0178 0x018C 0x01DC 0x01E6
0x01E7 0x01E9 0x021C 0x0220 0x0221 0x022B 0x023E 0x023F
```

The correct bank IDs for localized DP are:

```
0x0005 0x0006 0x000C 0x000E 0x000F 0x00BE 0x00C5 0x00CD
0x0141 0x0144 0x0157 0x0158 0x015C 0x015E 0x0167 0x016A
0x0173 0x0178 0x017E 0x017F 0x0180 0x0194 0x01E4 0x01EE
0x01EF 0x01F1 0x0224 0x0228 0x022A 0x0235 0x024B 0x024C
```

The Platinum table is normally:

```
0x0005 0x0006 0x000D 0x0011 0x0012 0x00C9 0x00D1 0x00DA
0x0168 0x016F 0x0185 0x0186 0x0187 0x0188 0x0192 0x0198
0x01A0 0x01A5 0x01AB 0x01AC 0x01AD 0x01C1 0x0211 0x0220
0x0221 0x0223 0x0258 0x025C 0x025D 0x0268 0x027B 0x027C
```

Change this to:

```
0x0005 0x0006 0x000E 0x0012 0x0013 0x00CA 0x00D2 0x00DB
0x0169 0x0170 0x0187 0x0188 0x018B 0x018C 0x0196 0x019C
0x01A6 0x01AB 0x01B1 0x01B2 0x01B3 0x01C7 0x0217 0x0226
0x0227 0x0229 0x025E 0x0262 0x0264 0x0270 0x0286 0x0287
```

This *should* be the end of this issue, but it's not, because GameFreak programming and in several spots they forget to use the tables and hardcode a if-DP-then-X-Else-Y value into the function. So we have to fix all of those. To keep it simpler, I'm not even going to use the original bank IDs, I'm going to replace all of these with the `0x1001 + ID` system that causes it to look up the result in the table.

Some of them are in pool loads, and we can just change the value:

- `+0x7D3C`: change `0x00000155` to `0x0000100C`
- `+0x7D40`: change `0x00000186` to `0x0000100C`
- `+0x7E58`: change `0x00000176` to `0x00001013`
- `+0x7E5C`: change `0x000001AD` to `0x00001015`

However there are three other places where they don't just have a pool load, they compute the value on-the-fly using `movs` and `lsls`, which is super annoying. To fix this, we need to rewrite parts of the code.

At `+0x7C0A`, write:

```
0x2210    movs  r2, #0x10
0x0212    lsls  r2, r2, #0x8
0x2010    movs  r0, #0x10
0x1812    adds  r2, r2, r0
0x686B    ldr   r3, [r5, #0x4]
0x46C0    mov   r8, r8 (nop)
```

At `+0x7CBE`, write:

```
0x2210    movs  r2, #0x10
0x0212    lsls  r2, r2, #0x8
0x201C    movs  r0, #0x1C
0x1812    adds  r2, r2, r0
0x46C0    mov   r8, r8 (nop)
0x46C0    mov   r8, r8 (nop)
```

Then finally at `+0x7E0E`, write:

```
0x4A13    ldr   r2, [pc, #0x4C]
0x2C00    cmp   r4, #0
0xD103    bne   0x02007E1C
0x2E00    cmp   r6, #0
0xD101    bne   0x02007E1C
0x240C    movs  r4, #0xC
0xE002    b     0x02007E22
0x0892    lsrs  r2, r2, #0x2
```

Almost done, there is one last thing to do. One random function has its own DP/Platinum bank tables of 3 banks each, all of which are just in the main bank table. No idea why they would even do this.

At `+0x5D62C` there is first the DP table:

```
0x0176 0x0178 0x0179
```

Immediately following that is the Platinum table:

```
0x01AB 0x01AD 0x01AC
```

Neither of these are needed, these banks are already covered in the main bank tables. Change both of them to:

```
0x1013 0x1015 0x1014
```

## Polish fixes

While it doesn't *crash* now and we can deposit and withdraw Pokemon, it still does a number of odd things that we have to fix.

### Fullwidth numbers

Because it's originally Japanese it formats all numerical values like stats or dates using fullwidth characters. The "proper" way to fix this is to change the fullwidth flag that gets passed into the number formatting function from 0 to 1 in every place it's called, but that would be really annoying to track down every single one, and we don't need fullwidth characters basically ever. So to globally disable this we can change the number formatter function to ignore the argument.

At `+0x7C90` we can change the instruction `0x9805` = `ldr r0, [sp, #0x14]` to instead be `movs r0, #1` = `0x2001`.

### Numeric padding

For some reason, when the SRL wants to pad numbers to fill a certain number of characters, it uses the wrong kind of space. It uses a `01DE` normal space, when it's meant to use a `01E2` numeric space. This is never used in the original Japanese, because the fullwidth digit flag is always on, which makes it instead use fullwidth spaces.

To fix this, write `0x000001E2` at +`0x164A8`.

### Date formatting

In every language except Japanese (and possibly Korean), it will format dates using an abbreviation of the month (Jan., Oct., etc). Japanese does not do this and just uses digits. As-is, met location dates will then display like "4 5, 2025". The function to properly format dates using the months isn't even in the SRL, we will have to add it ourselves. The bank ID for this is also not included in the global bank ID table, so we have to just hardcode it.

The first 0x800 bytes are libsyscall reserved, and are totally unused, so we can just write any extra functions we want there. Though, for compatibility and debugging purposes, I'm going to new functions in the `0x500`-`0x7FF` range. Some ROM loaders will place their own patches here, and some emulators will also refuse the file if the start isn't either encrypted data, decrypted data, or zeroes.

Back to the task, here is a function that does the month formatting:

```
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
```

We can assemble this with base address set to `0x02000500` (I recommend [this website](https://ret.futo.org/arm32/?thumb) for lazy assembling) and get these bytes:

```
76 B5 05 00 0F 4A 12 68 00 2A 01 D0 0E 4A 00 E0
0E 4A 01 20 1A 21 6B 68 07 F0 C4 F9 04 00 01 99
49 1E 0C 29 00 D3 00 21 EA 68 07 F0 15 FA 28 00
00 99 EA 68 00 23 07 F0 39 FB 20 00 07 F0 F8 F9
76 BD C0 46 88 76 13 02 6C 01 00 00 9E 01 00 00
```

(I have corrected `nop` here manually from `00 BF` to `C0 46`, though it doesn't really matter)

This then can get written to `+8` of the ARM9 binary, right after the fix bytes from before.

Next, there are five places where the game calls the integer formatter that we want to change to the new month formatter function.

- At `+0x261D4`, change the call from `0xF7E1 0xFD4A` to `0xF7DA 0xF994`
- At `+0x26258`, change the call from `0xF7E1 0xFD18` to `0xF7DA 0xF952`
- At `+0x262FC`, change the call from `0xF7E1 0xFCC6` to `0xF7DA 0xF900`
- At `+0x26480`, change the call from `0xF7E1 0xFC04` to `0xF7DA 0xF83E`
- At `+0x264E8`, change the call from `0xF7E1 0xFBD0` to `0xF7DA 0xF80A`

## Localization

While most of the strings and text in the game are pulled from msgdata, there are quite a number of strings that are hardcoded Japanese. These are all stored in one master table, located at `+0x6AD24`. It is of the format:

- Magic number: `0x20C5006X`, where `X` is 7 for Japanese while every other language uses 1. This number is not actually checked by the game at any point.
- List of string offsets and lengths: an array of pairs of 32-bit values which encode the distance *from the magic number in bytes* to that particular string, followed by the length of the string in *bytes*, including the terminator character.
- List of strings, encoded using the typical [Gen 4 character encoding](https://bulbapedia.bulbagarden.net/wiki/Character_encoding_(Generation_IV)) and `0xFFFF` terminated.

For example the unmodified SRL contains:

```
0x20C50067
0x0000033C 0x00000006
0x00000348 0x00000008
0x00000358 0x00000044
0x000003E0 0x0000002C
...
```

To get `string[3]`, you read the fourth entry, which is `+0x3E0`, add this to the address of the magic number, which is `0x0206AD24`, and arrive at `0x0206B104`, where you can begin reading 16-bit wide characters until there is a `0xFFFF`:

```
0x009D 0x008E 0x00F1 0x0079 0x000D 0xE000 0x001C 0x0005 0x000C 0x0010 ...
```

The total size of a buffer needed to hold this string is `0x2C`.

There are 103 strings in total in the Japanese Platinum SRL. The DP one only has 97, and a few are shifted around compared to Japanese, plus a few are deleted and new ones were added. So we cannot just purely copy over the localization table from other languages.

Instead I made this janky Python script that can do it, `localizer.py`. Extract the localization table out of the binary with a hex editor, and then you can do:

```
localizer.py unpack pt_ja.bin -o pt_ja.json
```

Play with that, edit it, compare it to versions extracted from DP SRLs, translate it, and then you can pack it back together into the binary format like:

```
localizer.py pack pt_en.json -o pt_en.bin
```

Then the binary can be copied back into the SRL ARM9 at the same starting address.

### Sorting issue

After localization another issue becomes apparent: when you filter Pokemon in the withdrawl menu, it's meant to let you pick by species, move, ability, type, nature, etc., and these are sorted alphabetically. The species names are already sorted, because this order is pulled from the various zukan narcs, but the others are sorted via a hardcoded order for Japanese. So we need to fix that.

- At `+0x62AB8` is a list of ability indexes, stored as u16s, sorted in alphabetical order. In Japanese, this order starts `0x0073`, `0x0001`, `0x002F`. Cross referencing this with the [list of abilities](https://bulbapedia.bulbagarden.net/wiki/List_of_Abilities_in_other_languages) shows it is Ice Body, Stench, Thick Fat, which is the order the abilities are sorted in the menus. There are 123 abilities in total, excluding Cacophony. These will all need to be replaced with the ability indices in the proper localized order.

- Just afterwards, at `+0x62BB0`, is the same thing as above, but for moves. In Japanese, this order starts `0x0167`, `0x00E7`, `0x01BA`. Cross referencing this with the [list of moves](bulbapedia.bulbagarden.net/wiki/List_of_moves_in_other_languages) shows it is Hammer Arm, Iron Tail, Iron Head. There are 466 move IDs in total, excluding Struggle with ID `0x009A`, and "-----", the default move with ID `0`. Like above these will all need to be replaced with the move indices in the proper localized order.

- At `+0x629DC` is a list of 25 32-bit integers indicating the order in which to display the natures. Refer to the [nature index list](https://bulbapedia.bulbagarden.net/wiki/Nature#List_of_Natures), and replace these with the indices in the proper localized order.

- At `+0x62998` is a list of 17 32-bit integers indicating the order in which to display the types, excluding ???-type with index `9`. Refer to the [type index list](https://bulbapedia.bulbagarden.net/wiki/Type#List_Of_Types), and replace these with the indices in the proper localized order.

#### Bucket issue

Although the text is now properly sorted, the way it is divided into buckets is not. By "buckets" I mean the groups ABC/DEF/GHI/JKL etc. that you can select from. For example, when viewing by species in English, the ABC group ends with Caterpie, meanwhile the DEF group starts with Celebi. There are 10 buckets available in total, and while these are technically totally customizable in the localization strings, we should probably stick to the official groupings used in the main games. In all languages except Japanese, 9 buckets are used and the tenth is labelled "-".

The bucket data is stored as a list of 10 32-bit integers, with each indicating the starting point of that bucket. For example, if the first three integers are `0, 10, 25`, then the first bucket will contain entries 0-9, the second bucket will contain entries 10-24, and the third bucket will start with 25. The tenth bucket goes from its starting point until the end of the data being grouped, whatever that may be. A bucket is empty and therefore not clickable if its number equals the number of items in the data set (493 for species, 123 for abilities, 466 for moves). Bucket data will need to be generated for the sorted names of the species, abilities, and moves.

The bucket data is located as follows:

- `+0x62A40` for the species names
- `+0x62A90` for the ability names
- `+0x62A68` for the move names

### Localizing the keyboards

The keyboard entry screen is accessible in order to rename boxes during depositing. This keyboard is all in Japanese, and with 4 panels instead of the normal 3.

First, the layout control characters of the top row needs to be fixed. At +`0x5FEFE`:
```
0xE002 0xE002 0xE003 0xE003 0xE004 0xE004 0xD004 0xD004 0xE007 0xE007 0xE007 0xE008 0xE008
```

Next, at `+0x1D7F2` (where `NamingScreen_ProcessInputs` lives) we must change the behavior of the `SELECT` button to cycle between only 3 keyboard panels instead of 4. We just change a `ble` to a `blt` by writing `0xDB01`.

At +`0x5FEC0` is `sHomeRowCursorXCoords`, a list of coordinate values for how the cursor moves onto the top button row. This must be changed to match localized Platinum:
```
0x0019 0x0039 0x0059
```

At +`0x60328` is `sSpriteAnimations` which controls the sprites for the buttons. This can be copied from English Platinum:
```
0x00000004 0x00000044 0x00000003 0x00000001
0x00000024 0x00000044 0x00000008 0x00000001
0x00000044 0x00000044 0x0000000D 0x00000001
0x00000000 0x000000C8
```

At +`0x603B8` is `sTouchHitboxes`, which should be self-explanatory. It too can be copied:
```
19 3C 00 00 00 00
39 3C 00 00 02 00
59 3C 00 00 04 00
00 C0 00 00 04 00
```

At +`0x1FAFE` is `NamingScreen_ProcessTouchInputs` which interprets the touch hitboxes from just before. We must change size of the button type for the panels by writing `0x251F` = `movs  r5, #0x1F`.


Finally, we have to replace the keyboard itself. Each row is stored separately, and there are 5 rows per panel, with 3 panels in total.

Panel 1:

Row 1 @ +`0x5FFC0`:
```
012B 012C 012D 012E 012F 0130 0131 0132 0133 0134 01DE 01AD 01AE
```

Row 2 @ +`0x5FFDC`:
```
0135 0136 0137 0138 0139 013A 013B 013C 013D 013E 01DE 01B3 01BE
```

Row 3 @ +`0x5FFF8`:
```
013F 0140 0141 0142 0143 0144 01DE 01DE 01DE 01DE 01DE 01BB 01BC
```

Row 4 @ +`0x5FF6C`:
```
01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE
```

Row 5 @ +`0x5FFA4`:
```
0121 0122 0123 0124 0125 0126 0127 0128 0129 012A 01DE 01DE 01DE
```

Panel 2:

Row 1 @ +`0x5FFC0`:
```
0145 0146 0147 0148 0149 014A 014B 014C 014D 014E 01DE 01AD 01AE
```

Row 2 @ +`0x5FFDC`:
```
014F 0150 0151 0152 0153 0154 0155 0156 0157 0158 01DE 01B3 01BE
```

Row 3 @ +`0x5FFF8`:
```
0159 015A 015B 015C 015D 015E 01DE 01DE 01DE 01DE 01DE 01BB 01BC
```

Row 4 @ +`0x5FF6C`:
```
01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE 01DE
```

Row 5 @ +`0x5FFA4`:
```
0121 0122 0123 0124 0125 0126 0127 0128 0129 012A 01DE 01DE 01DE
```

Panel 3:

Row 1 @ +`0x5FFC0`:
```
01AD 01AE 01C4 01C5 01AB 01AC 01DE 01DE 01DE 01BB 01BC 01DE 01DE
```

Row 2 @ +`0x5FFDC`:
```
01B4 01B5 01B2 01B3 01B9 01BA 01DE 01DE 01DE 01DE 01DE 01DE 01DE
```

Row 3 @ +`0x5FFF8`:
```
01AF 01B0 01C3 01D0 01C0 01D2 01BD 01BE 01BF 01B1 01C1 01DE 01DE
```

Row 4 @ +`0x5FF6C`:
```
01CB 01CC 01CD 01CE 01CF 01C6 01C8 01C9 01C7 01CA 01D1 01DE 01DE
```

Row 5 @ +`0x5FFA4`:
```
01D3 01D4 01D5 01D6 01D7 01D8 01D9 01DA 01DD 01DB 01DC 01DE 01DE
```

### PC Box dialog window

The window that pops up when you do anything in the PC box (selecting a Pokemon option, changing a box wallpaper, exiting, etc.) is actually slightly too narrow and some of our text will spill out of it. To widen it, we need to do two things:

First, the `WindowTemplate` struct at +`0x62508` can be changed to match English Platinum:
```
01 13 03 0C 10 ; { type, x, y, width, height }
```

Then two functions need to be changed to use the correct coordinates within the window.

First, within `ov19_021DB638` at +`0x34A94`: `0x202C` = `movs  r0, #0x2C`

Second, within `ov19_021DB684`:
- At +`0x34ADA` write `0x30E6` = `adds  r0, #0xE6`
- At +`0x34AE2` write `0x2318` = `movs  r3, #0x18`
- At +`0x34B04` write `0x2B0C` = `cmp   r3, #0x0C`
- At +`0x34B10` write `0x200C` = `movs  r0, #0x0C`
- At +`0x34B20` write `0x2213` = `movs  r2, #0x13`

### Summary screen

On the first page of the summary screen, there is a table of text including Pokedex number, species name, OT trainer name, OT ID number, and experience points. All of this is left-aligned in Japanese, but is meant to be center-aligned (or for EXP, right-aligned) in other languages. So we must fix this whole layout.

- For the non-shiny number display at +`0x23F5C`, write `0x2302` = `movs r3, #2` (align center)
- For the shiny number display in red at +`0x23F6C`, write `0x2302` = `movs r3, #2` (align center)
- For the OT ID number display at +`0x24004`, write `0x2302` = `movs r3, #2` (align center)
- For the current EXP display at +`0x2402A`, write `0x2301` = `movs r3, #1` (align right)
- For the EXP to next level display at +`0x24056`, write `0x2301` = `movs r3, #1` (align right)

Each of these text boxes also has a `WindowTemplate` object that needs to have its coordinates adjusted to match English Platinum. At +`0x61538` we can copy it:
```
0x06051801 0x023B0F02
0x08071701 0x02470F02
0x080B1701 0x02570F02
0x040D1901 0x02670F02
0x06111801 0x02710F02
0x06151801 0x027F0F02
```

Fixing the display of the species name and OT trainer name is trickier, because this text is of an indeterminate length, and must be measured to be properly centered. We can re-use existing code to do this at `020239C8` with some extra setup, but we need to rewrite a large chunk of code to do this, starting at +`0x23F72`:

```
0xB4F0           ;     push  {r4,r5,r6,r7}      // save reg
0x4D4C           ;     ldr   r5, [pc, 0x130]    // +1 ins. pc=02023F74+4 data=020240A8. r5 = 0x688
0x350C           ;     adds  r5, 0xC            // r5 = 0x694 / offset to strbuf
0x5966           ;     ldr   r6, [r4, r5]       // r6 = saved original strbuf pointer
0x2725           ;     movs  r7, #0x25
0x013F           ;     lsls  r7, #4             // r7 = 0x250
0x59E0           ;     ldr   r0, [r4, r7]       // load species pointer
0x5160           ;     str   r0, [r4, r5]       // store species into strbuf pointer
0x3F0C           ;     subs  r7, #0xC           // r7 = 0x244
0x59E1           ;     ldr   r1, [r4, r7]       // &ctx->windows[0]
0x3110           ;     adds  r1, #0x10          // &ctx->windows[species_name]
0x4A48           ;     ldr   r2, [pc, 0x120]    // +11 ins. pc=02023F88+4 data=020240AC. r2 = COLOR_BLACK
0x0020           ;     movs  r0, r4
0x2302           ;     movs  r3, #2
0xF7FF 0xFD1B    ;     bl    0x020239C8
0x4A47           ;     ldr   r2, [pc, #0x11C]   // +16 ins. pc=02023F92+4-2 data=020240B0. r2 = COLOR_RED (female)
0x3750           ;     adds  r7, #0x50          // r7 = 0x294
0x5DE0           ;     ldrb  r0, [r4, r7]       // r0 = ctx->trainer_sex
0x2800           ;     cmp   r0, #0
0xD101           ;     bne   color_ok
0x22C1           ;     movs  r2, #0xC1
0x0292           ;     lsls  r2, #0xA           // r2 = COLOR_BLUE (male)
                 ; color_ok:
0x3F3C           ;     subs  r7, #0x3C          // r7 = 0x258
0x59E0           ;     ldr   r0, [r4, r7]       // load trainer name pointer
0x5160           ;     str   r0, [r4, r5]       // store trainer name to strbuf pointer
0x3F14           ;     subs  r7, #0x14          // r7 = 0x244
0x59E1           ;     ldr   r1, [r4, r7]       // &ctx->windows[0]
0x3120           ;     adds  r1, #0x20          // &ctx->windows[trainer_name]
0x0020           ;     movs  r0, r4
0x2302           ;     movs  r3, #2
0xF7FF 0xFD0A    ;     bl    0x020239C8
0x5166           ;     str   r6, [r4, r5]       // restore original strbuf pointer
0xBCF0           ;     pop   {r4,r5,r6,r7}      // restore reg
0x46C0           ;     mov   r8, r8             // nop over rest of functionality that this is replacing
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
```

We also then need to do largely the same thing for the code that draws the sprites of type1/type2 of the Pokemon, to center the sprite if there is only one type. There is no function to do this for us, we just have to squeeze it in over the existing code somehow.

At +`0x22894`:
```
0x4E71           ;     ldr   r6, [pc, #0x1C4]   // r6=0x448
0x1976           ;     adds  r6, r6, r5         // r6=&ctx->sprites[sprite_type_1]
0x6830           ;     ldr   r0, [r6]
0x2101           ;     movs  r1, #1
0xF7E5 0xFE64    ;     bl    0x02008568
0x2726           ;     movs  r7, #0x26
0x013F           ;     lsls  r7, #0x4
0x197F           ;     adds  r7, r7, r5
0x783A           ;     ldrb  r2, [r7]
0x787B           ;     ldrb  r3, [r7, #1]
0x21D8           ;     movs  r1, #0xD8
0x429A           ;     cmp   r2, r3
0xD009           ;     beq   monotype
0x6870           ;     ldr   r0, [r6, #4]
0x2101           ;     movs  r1, #1
0xF7E5 0xFE58    ;     bl    0x02008568
0x6870           ;     ldr   r0, [r6, #4]
0x21E9           ;     movs  r1, #0xE9
0x2250           ;     movs  r2, #0x50
0xF7E5 0xFE5B    ;     bl    0x02008578
0x21C7           ;     movs  r1, 0xC7
                 ; monotype:
0x6830           ;     ldr   r0, [r6]
0x2250           ;     movs  r2, #0x50
0xF7E5 0xFE56    ;     bl    0x02008578
0xBDF8           ;     pop   {r3-r7, pc}
0x46C0           ;     mov   r8, r8
0x46C0           ;     mov   r8, r8
```

### Move power and accuracy alignment

The screen showing a move's power, accuracy, and description also has a similar text justification issue as the summary screen.

- At +`0x24BC2` is the padding mode for the move power, which must be changed to `0x2001` = `movs r0, #1` to pad with spaces
- At +`0x24BDC` is the justification for the move power, which must be changed to `0x2302` = `movs r3, #2` to center justify it
- At +`0x24BFE` is the padding mode for the move accuracy, which must be changed to `0x2001` = `movs r0, #1` to pad with spaces
- At +`0x24C18` is the justification for the move accuracy, which must be changed to `0x2302` = `movs r3, #2` to center justify it

### Replacing graphics

There are two graphics that need to be replaced: the Ranch logo that scrolls behind the warning screen, and the PC box buttons (the buttons are one sprite sheet containing all the states).

- The file for the PC box buttons is at `+0x6FA64`. This can be replaced with the same file taken from the corresponding language in the DP EU Ranch client SRL. The palette file can stay the same.
- The file for the Ranch logo is at `+0x73270` with its palette file following it at `+0x73AFC`. These will both need to be replaced with the updated graphic.

Note the original Ranch logo dimensions are 128x32. To make a 64x64 image tile properly, we can cheat a little and slice off the top half and slide it to the right, and use that instead.

In particular, we have to match the format and filesize originally used for this graphic. When importing to NitroPaint:

- Import the PNG
- Pick Create BG
- Change format to 4bpp Text 16x16
- Change palette count to 8
- Uncheck Char compression
- Import
- Close Screen editor
- Select Character Editor, File > Convert To > NCG
- Select Palette Editor, File > Convert To > NCL
- Save both

## Bug fixes

There are two bugs present in the original Japanese Platinum SRL that we have decided to fix for the localization.

First, when viewing a Pokemon's summary, it does not correctly parse the Platinum file save data when checking for the National Pokedex unlocked flag. As a result, all Pokedex numbers are displayed as if the player does not have the natdex unlocked.

To fix this, we will rewrite the function at +`0x17F4C` that is responsible for retrieving this flag:
```
0x4A04        ;     ldr   r2, =0x02137688
0x6812        ;     ldr   r2, [r2]
0x2A00        ;     cmp   r2, #0
0xD001        ;     beq   use_plat_idx
0x4A03        ;     ldr   r2, =0x00000139 // DP idx
0xE000        ;     b     get_flag
              ; use_plat_idx:
0x4A03        ;     ldr   r2, =0x0000031B // Plat idx
              ; get_flag:
0x5C80        ;     ldrb  r0, [r0, r2]
0x4770        ;     bx    lr
0x0000        ;     
0x02137688    ;     .word 0x02137688
0x00000139    ;     .word 0x00000139
0x0000031B    ;     .word 0x0000031B
```

The second bug is that it reads the user's selected menu box border (some number 1-20), and displays it correctly when connecting with DP, but for Platinum it uses the DP border graphics. This can be quite jarring, for example if the user has Platinum obrder #20 selected, which is a very plain and utilitarian white border, it will load DP #20, which is a frilly pink one.

To fix this, we first can make it load the Platinum graphic file when displaying windows on Platinum. All wehave to do is at +`0x3D08`, write `0xE01F` = `b 0x02003D4A` to skip over a block that checks for selectively load DP or Platinum.

This now has the side effect that the menu windows (outside of the PC boxes, at the screen to select what operation you want to do) will now use the Platinum frame #1, when they're meant to use the DP frame #1. This is probably why this bug existing in the first place, is DP #1 is used as a "system" frame.

Fixing this is slightly more complicated, we will write a new function that temporarily swaps out which graphic to use:

```
patch_sys_frame:
	push  {r0, r1, r2, r3}
	adr   r0, storage
	mov   r1, lr
	str   r1, [r0]                // Save LR in storage
	ldr   r2, dp_tbl              // Get DP and Pt tables
	ldr   r3, plat_tbl
	ldr   r1, [r3]
	str   r1, [r0, #4]            // Save Pt string in storage
	ldr   r1, [r2]                // copy DP string into Pt table
	str   r1, [r3]
	pop   {r0, r1, r2, r3}        // Restore registers/stack
	bl    0x020088CC              // Call func to draw window
	// No return, we can use r0
	ldr   r2, plat_tbl            // Get Pt table again
	ldr   r1, original_plat_str   // Restore Pt string
	str   r1, [r2]
	ldr   r0, outer_lr            // Return to lr from storage
	bx    r0
dp_tbl:
	.word 0x02067EE0+(0x26*4)     // DP table entry for borders
plat_tbl:
	.word 0x02068128+(0x26*4)     // Pt table entry for borders
storage:
outer_lr:
	.word 0
original_plat_str:
	.word 0
```

This will go in libsyscall space, toward the end to save room for the future EUR client's various FS needs, at `0x02000714`. Assembling it there gives these bytes:
```
0F B4 0A A0 71 46 01 60 06 4A 07 4B 19 68 41 60
11 68 19 60 0F BC 08 F0 CF F8 03 4A 04 49 11 60
02 48 00 47 78 7F 06 02 C0 81 06 02 00 00 00 00
00 00 00 00
```
Which can get written to +`0x714`.

Then, in order to call this function when we want to draw "system" text frames, we must change the call at +`0x3D350` to `0xFAFF0CEF` = `blx 0x02000714`.

## Fixing the client connection after rebooting into the SRL

After the Wii finishes the initial communication and distributes the SRL, the DS downloads it, but then it will fail to re-establish communication to the Wii. This is a GGID issue. The initial connection through eoo.dat already has the correct GGID for the region, but the client SRL has the Japanese GGID baked into it in two places: first at `+0x3C040` and again at `+0x3C168`. They both will need to be patched. The default Japanese value is `0x00000981`.

Change them to:
- `0x00400702` for English
- `0x00800236` for French
- `0x00800237` for German
- `0x00800238` for Italian
- `0x00800239` for Spanish

## Fixing the Wii-side distribution freeze

On the Wii side, there is another check that causes the system to freeze if it attempts to distribute a client SRL that doesn't match what it expects. This check compares the SRL data against an internal whitelist. All of these things have to match:

- Game name must be `POKEMON D`
- Game code must be `ADAJ`
- Maker code must be `01` (Nintendo)
- Revision must be 0
- Header CRC must be one of: `0x43D4`, `0x5940`, `0xA8D6`, `0x14D2`, `0x0BDE`
- `.version` section data must be `SDK4.01RELEASEplus1 [NINTENDO:BACKUP]` for the header CRC `0xA8D6`, or `SDK4.01RELEASEplus2 [NINTENDO:BACKUP]` for the other CRCs

All of this is already correct, except for the header CRC, which is recalculated when the new ARM9 binary is inserted. To fix this, we just have to open the patched SRL in a hex editor and rewrite the header CRC (at `+0x15E`) to be `0xA8D6` (since the `.version` data of the Japanese SRL uses SDK 4.01 plus1). This makes the header CRC no longer correct, but neither the Wii nor the DS check this, so we ignore it.
