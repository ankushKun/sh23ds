#pragma once

// The Cheats tab's story points (port/UI.md "Cheats", the port's own): saves made at the start of
// each chapter of the playtest chain (tests/playtest/run_chain.sh), written into cheatsaves.c by
// tools/cheat_saves.py. Each holds the flags and items the story gives James up to there.
typedef struct { unsigned short off; unsigned char value; } CheatSaveByte;
typedef struct {
	const char* name;            // the menu's row
	const char* what;            // the top screen's line
	const CheatSaveByte* bytes;  // the save's non-zero bytes
	int n;
} CheatSave;

extern const unsigned cheat_save_size;   // sizeof SaveFile when they were made (main.c checks it)
extern const CheatSave cheat_saves[];
extern const int cheat_save_count;
