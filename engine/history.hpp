#pragma once
#include "rules.hpp"
#include <vector>

namespace morris {
struct Profile {
    unsigned quiet_limit = 0;
    unsigned repetitions = 0;
    bool operator==(const Profile&) const = default;
};
inline constexpr Profile graph{}, human{50, 3};

// Store one frame per completed position. Only the reversible suffix
// contributes to repetition. Keeping older frames makes undo constant-time.
class Match {
    struct Frame {
        Key key;
        std::size_t quiet;
        Undo undo;
        bool operator==(const Frame&) const = default;
    };
    Position current;
    Profile policy;
    std::vector<Frame> frames;
public:
    explicit Match(Position p = {}, Profile profile = human) : current(p), policy(profile) {
        p.validate();
        if (profile.repetitions == 1) throw std::invalid_argument("repetition requires >=2 or 0");
        frames.push_back({p.key(), 0, {{0}}});
    }
    const Position& position() const { return current; }
    Profile profile() const { return policy; }
    std::size_t quiet() const { return frames.back().quiet; }
    std::size_t plies() const { return frames.size() - 1; }
    std::size_t occurrences() const {
        const auto start = frames.end() - 1 - static_cast<std::ptrdiff_t>(quiet());
        return std::count_if(start, frames.end(), [&](const Frame& f) {
            return f.key == frames.back().key;
        });
    }
    Status result() const {
        const auto decisive = status_valid(current);
        if (decisive != Status::ongoing) return decisive;
        if (policy.repetitions && occurrences() >= policy.repetitions) return Status::repetition;
        if (policy.quiet_limit && quiet() >= policy.quiet_limit) return Status::quiet;
        return Status::ongoing;
    }
    void push_generated(Move m) {
        const auto q = m.placement() || m.capture() ? 0 : quiet() + 1;
        Position next = current;
        const Undo u = make(next, m);
        frames.push_back({next.key(), q, u});
        current = next;
    }
    void play(Move m) {
        if (result() != Status::ongoing || !legal(current, m))
            throw std::invalid_argument("illegal move or game over");
        push_generated(m);
    }
    void pop() {
        if (!plies()) throw std::out_of_range("no turn to undo");
        unmake(current, frames.back().undo);
        frames.pop_back();
        assert(current.key() == frames.back().key);
    }
    bool operator==(const Match&) const = default;
};
} // namespace morris
