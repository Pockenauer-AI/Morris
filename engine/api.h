#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#ifdef _WIN32
#ifdef MORRIS_EXPORTS
#define MORRIS_API __declspec(dllexport)
#else
#define MORRIS_API __declspec(dllimport)
#endif
#else
#define MORRIS_API
#endif

// v1 caller owns all buffers. Return action count or negative error.
// status: 0 ongoing, 1 material loss, 2 blocked, 3 repetition, 4 quiet.
// phase: 0 placement, 1 sliding, 2 flying, -1 material loss.
MORRIS_API int morris_probe_v1(uint64_t key, uint16_t* moves, uint64_t* children,
                               int capacity, int* status, int* phase);
// Replay from a fresh history. Output arrays have n+1 elements, including root.
// Returns 0 on success, -1 on invalid input. Ignore outputs on any error.
MORRIS_API int morris_replay_v1(uint64_t key, unsigned quiet, unsigned repetitions,
                                const uint16_t* moves, int n, uint64_t* keys,
                                int* results, unsigned* clocks, unsigned* occurrences);
#ifdef __cplusplus
}
#endif
