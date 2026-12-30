#define MORRIS_EXPORTS
#include "api.h"
#include "history.hpp"

using namespace morris;

int morris_probe_v1(uint64_t key, uint16_t* moves, uint64_t* children, int capacity,
                    int* result, int* phase) {
    if (!moves || !children || !result || !phase || capacity < 0) return -1;
    try {
        Position p = Position::unpack(key);
        Moves list;
        generate_valid(p, list);
        if (list.count > capacity) return -2;
        *result = int(status_valid(p));
        *phase = *result == int(Status::material_loss) ? -1 : int(p.phase());
        int i = 0;
        for (auto m : list) {
            moves[i] = m.code;
            const auto undo = make(p, m);
            children[i++] = p.key();
            unmake(p, undo);
            if (p.key() != key) return -3;
        }
        return i;
    } catch (...) { return -1; }
}

int morris_replay_v1(uint64_t key, unsigned quiet, unsigned repetitions,
                      const uint16_t* moves, int n, uint64_t* keys, int* results,
                      unsigned* clocks, unsigned* occurrences) {
    if (!moves || !keys || !results || !clocks || !occurrences || n < 0) return -1;
    try {
        Match game(Position::unpack(key), {quiet, repetitions});
        auto record = [&](int i) {
            keys[i] = game.position().key();
            results[i] = int(game.result());
            clocks[i] = static_cast<unsigned>(game.quiet());
            occurrences[i] = static_cast<unsigned>(game.occurrences());
        };
        record(0);
        for (int i = 0; i < n; ++i) {
            game.play(Move::decode(moves[i]));
            record(i + 1);
        }
        for (int i = n; i > 0; --i) {
            game.pop();
            if (keys[i-1] != game.position().key() || results[i-1] != int(game.result()) ||
                clocks[i-1] != game.quiet() || occurrences[i-1] != game.occurrences()) return -3;
        }
        return 0;
    } catch (...) { return -1; }
}
