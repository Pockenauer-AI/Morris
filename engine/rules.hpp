#pragma once
#include "position.hpp"
#include <algorithm>

namespace morris {
// 9 sliders x degree 4 x 9 victims. Placement <=216. Flying <=54
// primary moves plus at most 3 completing pairs x 8 extra victims.
inline constexpr int max_moves = 324;
struct Moves {
    Move data[max_moves];
    int count = 0;
    void append(Move move) {
        assert(count < max_moves);
        data[count++] = move;
    }
    const Move* begin() const { return data; }
    const Move* end() const { return data + count; }
};

inline Status status_valid(const Position& p) {
    assert(p.consistent());
    if (p.total(p.side) < 3) return Status::material_loss;
    if (p.phase() != Phase::slide) return Status::ongoing;
    Mask own = p.us();
    while (own)
        if (board.neighbors[pop_first(own)] & p.empty()) return Status::ongoing;
    return Status::blocked_loss;
}

// Precondition for hot functions: validated Position, and (where needed)
// a complete Move just generated from it. Use try_make for untrusted actions.
inline void generate_valid(const Position& p, Moves& out) {
    assert(p.consistent());
    out.count = 0;
    if (p.total(p.side) < 3) return;
    const auto phase = p.phase();
    Mask eligible = 0;
    auto emit = [&](int from, Mask base, Mask targets) {
        while (targets) {
            const int to = pop_first(targets);
            if (mills_at(base | bit(to), to) && p.them()) {
                if (!eligible) {
                    eligible = p.them() & ~protected_stones(p.them());
                    if (!eligible) eligible = p.them();
                }
                Mask victims = eligible;
                while (victims) out.append(Move::encode(from, to, pop_first(victims)));
            } else {
                // In synthetic empty-victim fixtures, close without removal.
                out.append(Move::encode(from, to));
            }
        }
    };
    if (phase == Phase::place) {
        emit(none, p.us(), p.empty());
    } else {
        Mask sources = p.us();
        while (sources) {
            const int from = pop_first(sources);
            const Mask allowed = phase == Phase::fly ? board_mask : board.neighbors[from];
            emit(from, p.us() ^ bit(from), p.empty() & allowed);
        }
    }
}

inline Status status(const Position& p) {
    p.validate();
    return status_valid(p);
}
inline void generate(const Position& p, Moves& out) {
    p.validate();
    generate_valid(p, out);
}
inline bool legal(const Position& p, Move m) {
    Moves list;
    generate(p, list);
    return std::find(list.begin(), list.end(), m) != list.end();
}

inline Undo make(Position& p, Move m) {
    const int side = p.side;
    if (m.placement()) --p.hand[side];
    else p.stones[side] ^= bit(m.from());
    p.stones[side] |= bit(m.to());
    if (m.capture()) p.stones[side ^ 1] ^= bit(m.victim());
    p.side ^= 1;
    assert(p.consistent());
    return {m};
}
inline void unmake(Position& p, Undo u) {
    const Move m = u.move;
    if (m.capture()) p.stones[p.side] |= bit(m.victim());
    p.side ^= 1;
    p.stones[p.side] ^= bit(m.to());
    if (m.placement()) ++p.hand[p.side];
    else p.stones[p.side] |= bit(m.from());
    assert(p.consistent());
}
inline bool try_make(Position& p, Move m, Undo& undo) {
    if (!legal(p, m)) return false;
    undo = make(p, m);
    return true;
}
inline Position successor(Position p, Move m) {
    if (!legal(p, m)) throw std::invalid_argument("illegal move");
    make(p, m);
    return p;
}
} // namespace morris
