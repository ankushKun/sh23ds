#pragma once
#include <stdbool.h>

// The start-up check for the game data (a 3DS-only screen, no PC counterpart). sh23ds ships without
// the game: the player makes the pack from their own copy with the packer and copies it to the SD
// card, so a first start without it, or with it in the wrong folder or half copied, is common.
//
// True when pack_dir holds a finished pack. Otherwise shows on both screens what is wrong and how to
// make and copy the game data (with a QR code of the website's install guide), until START or the
// HOME Menu closes the app, and returns false: main() then exits. Call it after gfxInitDefault and
// before consoleInit and C3D_Init, since it takes both screens for libctru's console.
bool nodata_check(const char* pack_dir);

// The pack's format against what this build reads (3DS-only). The packer writes pack.txt
// ("format N") since 0.3.1; a pack without it is older. NULL when the pack will do, else a line for
// the play page: an older pack still plays, without what later converters added (0.3.0's lacks the
// item icons and six item menu models; 0.2.2's also every stage wall, the hair's transparent parts,
// the fire and lake light textures and the last stairs' model).
const char* nodata_pack_problem(const char* pack_dir);
