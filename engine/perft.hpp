#pragma once
#include "history.hpp"
#include <limits>
#include <utility>

namespace morris {
struct Counts {
    Key nodes = 0, early = 0, captures = 0, mills = 0, doubles = 0;
    Key placements = 0, slides = 0, flights = 0;

    void add(const Counts& b) {
        // Every other counter is bounded by nodes.
        if (std::numeric_limits<Key>::max() - nodes < b.nodes)
            throw std::overflow_error("perft exceeds 64-bit range");
        nodes += b.nodes;
        early += b.early;
        captures += b.captures;
        mills += b.mills;
        doubles += b.doubles;
        placements += b.placements;
        slides += b.slides;
        flights += b.flights;
    }
    void frontier(const Position& p, Move m) {
        ++nodes;
        if (m.placement()) ++placements;
        else if (p.phase() == Phase::fly) ++flights;
        else ++slides;
        if (m.capture()) ++captures;
        if (m.capture() || !p.them()) {
            const auto base = m.placement() ? p.us() : p.us() ^ bit(m.from());
            const int formed = mills_at(base | bit(m.to()), m.to());
            mills += formed != 0;
            doubles += formed == 2;
        }
    }
    bool operator==(const Counts&) const = default;
};
struct Perft {
    Counts total;
    std::vector<std::pair<Move, Counts>> divide;
};

namespace detail {
template<bool track>
Counts visit(Position& p, Match& match, int depth, bool leaf, Perft* split) {
    if (!depth) return {1};
    Moves list;
    if (track && match.result() != Status::ongoing) return {Key(leaf), Key(leaf)};
    generate_valid(p, list);
    if (!list.count) return {Key(leaf), Key(leaf)};
    Counts out;
    for (Move m : list) {
        Counts sub;
        if (depth == 1) {
            sub.frontier(p, m);
        } else if constexpr (track) {
            match.push_generated(m);
            Position child = match.position();
            sub = visit<true>(child, match, depth - 1, leaf, nullptr);
            match.pop();
        } else {
            const auto undo = make(p, m);
            sub = visit<false>(p, match, depth - 1, leaf, nullptr);
            unmake(p, undo);
        }
        out.add(sub);
        if (split) split->divide.emplace_back(m, sub);
    }
    return out;
}
} // namespace detail

inline Perft perft(Match root, int depth, bool leaf = false, bool divide = false) {
    if (depth < 0 || depth > 64) throw std::invalid_argument("depth outside 0..64");
    Perft out;
    Position p = root.position();
    Perft* split = divide ? &out : nullptr;
    out.total = root.profile() == graph
        ? detail::visit<false>(p, root, depth, leaf, split)
        : detail::visit<true>(p, root, depth, leaf, split);
    return out;
}
} // namespace morris
