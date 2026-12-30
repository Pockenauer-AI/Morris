# M1 wire contract v1

Stable domain is the standard completed turn defined in [GAME_RULES](GAME_RULES.md). Coordinates are [zero-based native indices](ENGINE_SPECIFICATION.md#coordinate-contract). All wire integers are unsigned. For binary files write exactly the indicated width in little-endian order. For JSON use the CLI hex string for position keys, which can exceed JavaScript's safe integer precision. In a future browser use BigInt or two words. No raw C++ struct or host padding is a file format.

## Position

| Bits inclusive | Width | Field |
|---|---:|---|
| 0–23 | 24 | White board mask |
| 24–47 | 24 | Black board mask |
| 48–51 | 4 | White stones still in hand |
| 52–55 | 4 | Black stones still in hand |
| 56 | 1 | Mover, White 0 or Black 1 |
| 57–63 | 7 | Must be zero |

Each mask uses bit i for point i. A board alone can be stored in six bytes. A turn position needs 57 meaningful bits and **eight serialized bytes**. The C++ object stores two uint32 masks, two uint8 reserves and one uint8 mover (12 bytes including padding on measured x64 MSVC). `Position::key()` concatenates fields. No distinct validated positions have the same key because slicing the fields is a left inverse. `Position::unpack` rejects reserved bits and validates the result. [Checked domain](ENGINE_SPECIFICATION.md#input-domain).

Text syntax is `WWWWWW/BBBBBB/hh/s`, six hex digits per mask followed by two decimal hand digits in White, Black order and a lowercase mover. Length 18 ASCII bytes excluding delimiters outside the record. The parser also accepts `start` and `0x` with 16 hex digits. Example vectors:

| State | Text | Key | Binary bytes in order |
|---|---|---|---|
| Start | `000000/000000/99/w` | `0x0099000000000000` | `00 00 00 00 00 00 99 00` |
| After a4 | `000001/000000/89/b` | `0x0198000000000001` | `01 00 00 00 00 00 98 01` |
| After a7 b6 d7 f6 g7xb6 | `00000e/000800/67/b` | `0x017600080000000e` | `0e 00 00 00 08 00 76 01` |

## Move

| Bits | Field | Accepted values |
|---|---|---|
| 0–4 | Origin | 0–23 or 31 for placement |
| 5–9 | Destination | 0–23 |
| 10–14 | Removed stone | 0–23 or 31 for no capture |
| 15 | Reserved | 0 |

All actual points in a move must differ. Exactly **13,272 of 65,536** words are structurally valid. Per destination there is one placement without a victim, 23 placements with one, 23 movements without one and 23×22 movements with one. Board-dependent legality is checked separately. Both serialized and native moves are two bytes. Undo stores the move alone in two bytes. Match frames additionally store the prior context through the vector of position keys and clocks.

Notation uses a two-character destination, optionally prefixed by origin and hyphen, optionally suffixed by x and victim. For example `a4` is word 31775 (bytes `1f 7c`), `g7xb6` is 9343 (`7f 24`) and `g4-g7xe4` is 20580 (`64 50`). The CLI lists complete turns in deterministic source, destination, victim order. These codes are a transport convention. A future policy may score only the legal list, factor choices, or use another mapping.

## Identity by consumer

| Use | Required identity |
|---|---|
| Literal repetition | Exact position key. Compare fixed colors, both reserves and actual board orientation. No canonicalization or clock. |
| Position-only search | Exact key or geometric canonical representative under the same game rules. `search_hash(key)` uses a fixed multiply/xor finalizer to mix bucket bits. Compare stored keys to resolve truncated bucket collisions. |
| Tablebase | Convert masks to the teacher's point order, then extract mover and opponent counts and reserves. Keep the teacher identifier and profile outside the 57 bits. Native keys are not table offsets. |
| Datasets | [Canonical mover-relative tuple](SYMMETRIES.md). Group equivalent turn families before augmentation. Never relabel a Black placement as a literal White turn with incompatible hands. |
| Actual match | Profile, current position, quiet length and sufficient repetition history. Retain the initial key, two uint32 limits and ordered two-byte moves to reconstruct via replay. A position snapshot alone starts fresh. |

No Zobrist table or incremental hash is maintained. The underlying collision-free identity is cheap to reconstruct from five fields. Avoiding redundant mutable hash state simplifies undo and deterministic verification. The mixer uses the output transformation and constants of [Vigna's 2015 SplitMix implementation](https://prng.di.unimi.it/splitmix.c), with the position key as input and no generator state. A future truncated or history-sensitive search key needs its own analysis.

Terminal status codes for the C bridge are 0 ongoing, 1 loss by material, 2 loss by blockage, 3 repetition and 4 quiet limit. A loss is for the current mover. None of these codes is a solved value for a playable position.
