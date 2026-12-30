#pragma once
#include "geometry.hpp"
#include <cassert>
#include <stdexcept>

namespace morris {
struct Move {
    std::uint16_t code;

    static constexpr Move encode(int from, int to, int victim = none) {
        if (to < 0 || to >= 24 || (from != none && (from < 0 || from >= 24)) ||
            (victim != none && (victim < 0 || victim >= 24)) ||
            from == to || victim == to || (from != none && from == victim))
            throw std::invalid_argument("invalid move fields");
        return {static_cast<std::uint16_t>(from | (to << 5) | (victim << 10))};
    }
    constexpr int from() const { return code & 31; }
    constexpr int to() const { return (code >> 5) & 31; }
    constexpr int victim() const { return code >> 10; }
    constexpr bool placement() const { return from() == none; }
    constexpr bool capture() const { return victim() != none; }
    static constexpr Move decode(unsigned word) {
        if (word >= 32768) throw std::invalid_argument("reserved move bit");
        const Move m{static_cast<std::uint16_t>(word)};
        return encode(m.from(), m.to(), m.victim());
    }
    constexpr bool operator==(const Move&) const = default;
};
struct Undo {
    Move move;
    constexpr bool operator==(const Undo&) const = default;
};
static_assert(sizeof(Move) == 2 && sizeof(Undo) == 2);

enum class Phase { place, slide, fly };
enum class Status { ongoing, material_loss, blocked_loss, repetition, quiet };
struct Sector { int us, them, hand, other_hand; };

struct Position {
    Mask stones[2]{};
    std::uint8_t hand[2]{9, 9};
    std::uint8_t side = 0;

    constexpr bool operator==(const Position&) const = default;
    constexpr Mask us() const { return stones[side]; }
    constexpr Mask them() const { return stones[side ^ 1]; }
    constexpr Mask empty() const { return board_mask ^ (stones[0] | stones[1]); }
    constexpr int total(int player) const { return std::popcount(stones[player]) + hand[player]; }
    constexpr Sector sector() const {
        return {std::popcount(us()), std::popcount(them()), hand[side], hand[side ^ 1]};
    }
    constexpr Phase phase() const {
        if (hand[side]) return Phase::place;
        return std::popcount(us()) == 3 ? Phase::fly : Phase::slide;
    }
    constexpr bool structural() const {
        return side <= 1 && !((stones[0] | stones[1]) & ~board_mask) &&
               !(stones[0] & stones[1]) && total(0) <= 9 && total(1) <= 9;
    }
    // Local turn constraints, deliberately not a reachability proof.
    constexpr bool consistent() const {
        return structural() && total(side) >= 2 && total(side ^ 1) >= 3 &&
               ((!hand[0] && !hand[1]) || hand[1] == hand[0] + side);
    }
    void validate() const {
        if (!structural()) throw std::invalid_argument("invalid masks, counts or side");
        if (!consistent()) throw std::invalid_argument("inconsistent material or placement turn");
    }

    // Fast accessors require a validated position. Never serialize struct padding.
    constexpr Key key() const {
        return stones[0] | (Key(stones[1]) << 24) | (Key(hand[0]) << 48) |
               (Key(hand[1]) << 52) | (Key(side) << 56);
    }
    static Position unpack(Key k) {
        if (k >> 57) throw std::invalid_argument("reserved position bits");
        Position p{{Mask(k) & board_mask, Mask(k >> 24) & board_mask},
                   {std::uint8_t((k >> 48) & 15), std::uint8_t((k >> 52) & 15)},
                   std::uint8_t(k >> 56)};
        p.validate();
        return p;
    }
};

// Fixed integer finalizer for bucket selection. Compare the exact key on lookup.
constexpr Key search_hash(Key k) {
    k ^= k >> 30;
    k *= 0xbf58476d1ce4e5b9ULL;
    k ^= k >> 27;
    k *= 0x94d049bb133111ebULL;
    return k ^ (k >> 31);
}
} // namespace morris
