#pragma once
#include <array>
#include <bit>
#include <cstdint>
#include <string_view>

namespace morris {
using Mask = std::uint32_t;
using Key = std::uint64_t;
inline constexpr int none = 31;
inline constexpr Mask board_mask = (1u << 24) - 1;
inline constexpr std::array<std::string_view, 24> coordinates{
    "a4","a7","d7","g7","g4","g1","d1","a1",
    "b4","b6","d6","f6","f4","f2","d2","b2",
    "c4","c5","d5","e5","e4","e3","d3","c3"
};
constexpr Mask bit(int point) { return Mask{1} << point; }
inline int pop_first(Mask& m) {
    const int point = std::countr_zero(m);
    m &= m - 1;
    return point;
}

struct Geometry {
    std::array<Mask, 24> neighbors{};
    std::array<Mask, 16> mills{};
    std::array<std::array<Mask, 2>, 24> through{};
    std::array<std::array<int, 3>, 16> lines{};

    consteval Geometry() {
        int n = 0;
        std::array<int, 24> degree{};
        auto line = [&](int a, int b, int c) {
            lines[n] = {a, b, c};
            const Mask mask = bit(a) | bit(b) | bit(c);
            mills[n++] = mask;
            neighbors[a] |= bit(b);
            neighbors[b] |= bit(a) | bit(c);
            neighbors[c] |= bit(b);
            for (int p : {a, b, c}) through[p][degree[p]++] = mask;
        };
        for (int ring : {0, 8, 16})
            for (int i = 0; i < 8; i += 2)
                line(ring + (i + 7) % 8, ring + i, ring + (i + 1) % 8);
        for (int i = 0; i < 8; i += 2) line(i, i + 8, i + 16);
    }
};
inline constexpr Geometry board{};

// The destination must be occupied in the post-arrival mask.
inline int mills_at(Mask stones, int point) {
    const auto& m = board.through[point];
    return int((stones & m[0]) == m[0]) + int((stones & m[1]) == m[1]);
}
inline Mask protected_stones(Mask stones) {
    Mask result = 0;
    for (Mask m : board.mills)
        if ((stones & m) == m) result |= m;
    return result;
}
} // namespace morris
