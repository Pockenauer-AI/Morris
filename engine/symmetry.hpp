#pragma once
#include "position.hpp"

namespace morris {
struct Symmetry {
    // IDs 0..15: two rotation bits, reflection, ring exchange.
    int id;
    explicit constexpr Symmetry(int value = 0) : id(value) {
        if (value < 0 || value >= 16) throw std::invalid_argument("invalid symmetry");
    }
    constexpr int point(int x) const {
        if (x == none) return none;
        if (x < 0 || x >= 24) throw std::invalid_argument("invalid symmetry point");
        const int ring = id & 8 ? 2 - x / 8 : x / 8;
        const int offset = (id & 4 ? -x : x) + 2 * (id & 3);
        return 8 * ring + (offset & 7);
    }
    constexpr Symmetry inverse() const {
        return Symmetry(id & 4 ? id : (id & 8) | ((-id) & 3));
    }
    // Apply this map first, then b.
    constexpr Symmetry then(Symmetry b) const {
        const int k = (b.id & 4 ? -id : id) + b.id;
        return Symmetry(((id ^ b.id) & 12) | (k & 3));
    }
    constexpr Move transform(Move m) const {
        return Move::encode(point(m.from()), point(m.to()), point(m.victim()));
    }
    Mask transform_mask(Mask mask) const;
    Position transform(Position p) const {
        p.validate();
        for (Mask& mask : p.stones) mask = transform_mask(mask);
        return p;
    }
};

inline constexpr auto ring_map = [] {
    std::array<std::array<std::uint8_t, 256>, 8> table{};
    for (int id = 0; id < 8; ++id)
        for (int byte = 1; byte < 256; ++byte) {
            const int low = std::countr_zero(unsigned(byte));
            table[id][byte] = std::uint8_t(table[id][byte & (byte - 1)] | bit(Symmetry(id).point(low)));
        }
    return table;
}();

inline Mask Symmetry::transform_mask(Mask x) const {
    if (x & ~board_mask) throw std::invalid_argument("invalid symmetry mask");
    const auto& t = ring_map[id & 7];
    const Mask outer = t[x & 255], inner = t[x >> 16];
    const Mask mid = Mask(t[(x >> 8) & 255]) << 8;
    return mid | ((id & 8) ? (outer << 16) | inner : (inner << 16) | outer);
}

struct Canonical {
    Position position;
    Symmetry map;
};
inline Canonical canonical_valid(const Position& p) {
    assert(p.consistent());
    Canonical best{p, Symmetry{}};
    for (int i = 1; i < 16; ++i) {
        const Symmetry s(i);
        const auto w = s.transform_mask(p.stones[0]);
        if (w > best.position.stones[0]) continue;
        const auto b = s.transform_mask(p.stones[1]);
        if (w == best.position.stones[0] && b >= best.position.stones[1]) continue;
        best.position.stones[0] = w;
        best.position.stones[1] = b;
        best.map = s;
    }
    return best;
}

inline Canonical canonical(const Position& p) {
    p.validate();
    return canonical_valid(p);
}

// Not a fixed-color Position: during placement the mover may have one
// more reserve than the opponent. Keep this view outside literal history.
struct Relative {
    Mask us, them;
    int hand, other_hand;
};
inline Relative relative(const Position& p) {
    p.validate();
    return {p.us(), p.them(), p.hand[p.side], p.hand[p.side ^ 1]};
}
inline Relative canonical_relative(const Position& p) {
    Relative best = relative(p);
    for (int i = 1; i < 16; ++i) {
        const Symmetry s(i);
        const Mask a = s.transform_mask(p.us()), b = s.transform_mask(p.them());
        if (a < best.us || (a == best.us && b < best.them)) {
            best.us = a;
            best.them = b;
        }
    }
    return best;
}
} // namespace morris
