#include "engine/notation.hpp"
#include "engine/perft.hpp"
#include "engine/symmetry.hpp"
#include <chrono>
#include <iostream>
#include <random>

using namespace morris;

namespace {
#define CHECK(condition) do { if (!(condition)) throw std::runtime_error( \
    "line " + std::to_string(__LINE__) + ": " #condition); } while (false)

template<class F> void invalid(F fn) {
    try { fn(); }
    catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid input accepted");
}

void encodings() {
    unsigned valid = 0;
    for (unsigned i = 0; i < 65536; ++i) {
        const unsigned a = i % 32, b = i / 32 % 32, c = i / 1024;
        const bool ok = (a < 24 || a == 31) && b < 24 && (c < 24 || c == 31) &&
                        a != b && b != c && (a == 31 || a != c);
        if (!ok) {
            invalid([&] { Move::decode(i); });
            continue;
        }
        const auto m = Move::decode(i);
        CHECK(m.code == i && parse_move(notation(m)) == m);
        ++valid;
    }
    CHECK(valid == 24 * (1 + 23 + 23 + 23 * 22));
    invalid([] { Position::unpack(Key{1} << 57); });
    invalid([] { Move::decode(65536); });
    Position p;
    p.side = 2;
    CHECK(!p.structural());
    invalid([&] { p.validate(); });
    invalid([&] { Moves moves; generate(p, moves); });
    invalid([&] { (void)status(p); });
    invalid([&] { (void)canonical(p); });
    p = Position{};
    p.stones[0] = 1u << 24;
    CHECK(!p.structural());
    p = Position{};
    p.hand[0] = 8;
    CHECK(p.structural() && !p.consistent());
    invalid([&] { p.validate(); });
    CHECK(search_hash(Position{}.key()) == search_hash(0x0099000000000000ULL));
    CHECK(!(Position{}.key() & (Key{1} << 56)));
    p = Position{};
    Undo undo{};
    CHECK(!try_make(p, parse_move("a7xb2"), undo) && p == Position{});
    CHECK(try_make(p, parse_move("a7"), undo));
    CHECK(p == successor(Position{}, parse_move("a7")));
    unmake(p, undo);
    CHECK(p == Position{});
    invalid([&] { (void)successor(p, parse_move("a7-d7")); });
    const auto a = parse_position("800016/10a100/00/w");
    const auto b = parse_position("10a100/800016/00/b");
    CHECK(a.key() != b.key() && canonical_relative(a).us == canonical_relative(b).us);
    CHECK(canonical_relative(a).them == canonical_relative(b).them);
    CHECK(parse_position("000006/000000/77/w").key() != parse_position("000006/000000/66/w").key());
    CHECK(a.key() != parse_position("800016/10a100/00/b").key());
    std::cout << "move_words=65536 valid=" << valid << '\n';
}

void history_tests() {
    const auto start = parse_position("80000e/10a100/00/w");
    const char* cycle[]{"c3-d3", "b2-d2", "d3-c3", "d2-b2"};
    for (Profile policy : {human, graph, Profile{4, 0}, Profile{0, 2}, Profile{4, 2}}) {
        Match game(start, policy);
        const auto saved = game;
        for (auto s : cycle) game.play(parse_move(s));
        CHECK(game.quiet() == 4 && game.position() == start && game.occurrences() == 2);
        const Status expected = policy.repetitions == 2 ? Status::repetition :
                                policy.quiet_limit == 4 ? Status::quiet : Status::ongoing;
        CHECK(game.result() == expected);
        if (policy == human) {
            for (auto s : cycle) game.play(parse_move(s));
            CHECK(game.result() == Status::repetition);
        }
        if (game.result() != Status::ongoing)
            invalid([&] { game.play(parse_move(cycle[0])); });
        while (game.plies()) game.pop();
        CHECK(game == saved);
    }
    Match reopening(start, {3, 0});
    reopening.play(parse_move("g7-g4"));
    reopening.play(parse_move("b2-d2"));
    const Match before = reopening;
    reopening.play(parse_move("g4-g7xe4"));
    CHECK(reopening.quiet() == 0 && reopening.position().phase() == Phase::fly);
    reopening.pop();
    CHECK(reopening == before);
    Match blockade(parse_position("0000aa/000451/00/b"), {1, 0});
    blockade.play(parse_move("d6-d7"));
    CHECK(blockade.quiet() == 1 && blockade.result() == Status::blocked_loss);
    Match final_turn(parse_position("000f00/900006/01/b"), {1, 0});
    final_turn.play(parse_move("g7xb4"));
    CHECK(final_turn.quiet() == 0 && final_turn.position().phase() == Phase::fly);
    invalid([] { Match bad({}, {0, 1}); });
}

void symmetry_tests() {
    for (int i = 0; i < 16; ++i) {
        const Symmetry s(i);
        for (int j = 0; j < 16; ++j) {
            const Symmetry t(j);
            for (int k = 0; k < 24; ++k)
                CHECK(t.point(s.point(k)) == s.then(t).point(k));
        }
        CHECK(s.then(s.inverse()).id == 0);
        for (Mask m : board.mills) {
            auto transformed = s.transform_mask(m);
            CHECK(std::find(board.mills.begin(), board.mills.end(), transformed) != board.mills.end());
        }
        for (int k = 0; k < 24; ++k)
            CHECK(s.transform_mask(board.neighbors[k]) == board.neighbors[s.point(k)]);
    }
    invalid([] { Symmetry bad(16); });
    invalid([] { (void)Symmetry(1).point(-1); });
    invalid([] { (void)Symmetry(2).point(24); });
    invalid([] { (void)Symmetry(3).transform_mask(1u << 24); });
    invalid([] { (void)Symmetry(4).transform(Move{65535}); });
    invalid([] { (void)Symmetry(5).transform(Position{{1, 1}, {0, 0}, 0}); });
}

// Per-orientation membership stamps avoid sorting and quadratic searches.
std::array<unsigned, 32768> stamps{};
unsigned epoch = 0;
Key mapped_turns = 0;
void equivariance(const Position& p) {
    Moves list;
    generate(p, list);
    const auto c = canonical(p);
    CHECK(canonical(c.position).map.id == 0);
    CHECK(c.map.inverse().transform(c.position) == p);
    const auto rc = canonical_relative(p);
    for (int i = 0; i < 16; ++i) {
        const Symmetry s(i);
        const Position q = s.transform(p);
        CHECK(q.consistent() && status(p) == status(q));
        CHECK(canonical(q).position == c.position);
        const auto rq = canonical_relative(q);
        CHECK(rq.us == rc.us && rq.them == rc.them);
        Moves mapped;
        generate(q, mapped);
        CHECK(list.count == mapped.count);
        ++epoch;
        for (Move m : mapped) {
            CHECK(stamps[m.code] != epoch);
            stamps[m.code] = epoch;
        }
        for (Move m : list) {
            const Move t = s.transform(m);
            CHECK(stamps[t.code] == epoch && s.inverse().transform(t) == m);
            stamps[t.code] = 0;
            Position a = p, b = q;
            const auto u = make(a, m);
            make(b, t);
            CHECK(a.consistent() && s.transform(a) == b);
            CHECK(status(a) == status(b));
            unmake(a, u);
            CHECK(a == p);
            ++mapped_turns;
        }
    }
}

void sampled() {
    std::mt19937 rng(17011);
    Key turns = 0, roots = 0;
    for (int game = 0; game < 250; ++game) {
        Match history;
        std::vector<Position> prior;
        while (history.plies() < 500 && history.result() == Status::ongoing) {
            auto p = history.position();
            CHECK(Position::unpack(p.key()) == p && parse_position(notation(p)) == p);
            CHECK(!legal(p, Move{65535}));
            Moves list;
            generate(p, list);
            CHECK(list.count > 0);
            if (roots % 4 == 0) equivariance(p);
            for (auto m : list) {
                const auto key = p.key();
                const auto u = make(p, m);
                CHECK(p.consistent() && Position::unpack(p.key()) == p);
                unmake(p, u);
                CHECK(p.key() == key && p == history.position());
                ++turns;
            }
            prior.push_back(p);
            history.play(list.data[rng() % list.count]);
            ++roots;
        }
        while (!prior.empty()) {
            history.pop();
            CHECK(history.position() == prior.back());
            prior.pop_back();
        }
        CHECK(history == Match{});
    }
    CHECK(mapped_turns > 1000000);
    std::cout << "seed=17011 positions=" << roots << " turns=" << turns
              << " symmetry_turn_checks=" << mapped_turns << '\n';
}

void exhaustive() {
    // All relative 3-v-3 placements. Every source can fly to 18 empties.
    // The remaining pair completes at most one triple. With three opposing
    // stones either none or all are protected, hence precisely three victims.
    std::vector<Mask> sets;
    for (int i = 0; i < 24; ++i)
        for (int j = i + 1; j < 24; ++j)
            for (int k = j + 1; k < 24; ++k) sets.push_back(bit(i) | bit(j) | bit(k));
    Key roots = 0, representatives = 0, turns = 0, captures = 0;
    std::array<Mask, 24 * 24> completion{};
    for (auto [x,y,z] : board.lines) {
        completion[24*x+y] = completion[24*y+x] = bit(z);
        completion[24*x+z] = completion[24*z+x] = bit(y);
        completion[24*y+z] = completion[24*z+y] = bit(x);
    }
    for (Mask us : sets) for (Mask them : sets) {
        if (us & them) continue;
        Position p{{us, them}, {0, 0}, 0};
        ++roots;
        if (p == canonical(p).position) {
            equivariance(p);
            ++representatives;
        }
        Moves moves;
        generate(p, moves);
        CHECK(status(p) == Status::ongoing);
        ++epoch;
        for (Move m : moves) {
            CHECK(stamps[m.code] != epoch);
            stamps[m.code] = epoch;
            const Undo undo = make(p, m);
            CHECK(p.consistent() && p.side == 1);
            CHECK(p.stones[0] == ((us & ~bit(m.from())) | bit(m.to())));
            CHECK(p.stones[1] == (m.capture() ? them & ~bit(m.victim()) : them));
            CHECK(status(p) == (m.capture() ? Status::material_loss : Status::ongoing));
            unmake(p, undo);
            CHECK(p.key() == (us | (Key(them) << 24)));
            ++turns;
        }
        int expected = 0;
        Mask sources = us;
        while (sources) {
            const int a = pop_first(sources);
            Mask pair = us ^ bit(a);
            const int b = pop_first(pair), c = pop_first(pair);
            const Mask win = completion[24*b+c];
            Mask empty = p.empty();
            while (empty) {
                const int to = pop_first(empty);
                if (win == bit(to)) {
                    Mask victims = them;
                    while (victims) {
                        CHECK(stamps[Move::encode(a, to, pop_first(victims)).code] == epoch);
                        ++expected;
                        ++captures;
                    }
                } else {
                    CHECK(stamps[Move::encode(a, to).code] == epoch);
                    ++expected;
                }
            }
        }
        CHECK(expected == moves.count);
    }
    CHECK(roots == 2691920 && representatives == 169626);
    std::cout << "3v3 positions=" << roots << " representatives=" << representatives
              << " turns=" << turns << " captures=" << captures
              << " symmetry_turn_checks=" << mapped_turns << '\n';
}
} // namespace

int main(int argc, char** argv) try {
    const auto start = std::chrono::steady_clock::now();
    if (argc == 2 && std::string_view(argv[1]) == "--exhaustive") exhaustive();
    else if (argc == 1) {
        encodings();
        history_tests();
        symmetry_tests();
        sampled();
    } else throw std::invalid_argument("expected --exhaustive or no arguments");
    std::cout << "PASS seconds=" << std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count() << '\n';
} catch (const std::exception& e) {
    std::cerr << "FAIL " << e.what() << '\n';
    return 1;
}
