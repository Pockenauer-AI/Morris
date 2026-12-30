#include "engine/notation.hpp"
#include "engine/perft.hpp"
#include "engine/symmetry.hpp"
#include <chrono>
#include <iostream>

#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#endif

using namespace morris;

namespace {
#ifdef _MSC_VER
#define NOINLINE __declspec(noinline)
#else
#define NOINLINE __attribute__((noinline))
#endif

// Keep all stores observable across a real call boundary, including restoration.
// No LTCG/LTO. The reported microbenchmarks include calls and checksum work.
NOINLINE int enumerate(const Position& p, Moves& out) {
    generate_valid(p, out);
    return out.count;
}
NOINLINE Key push(Position& p, Move m) {
    make(p, m);
    return p.key();
}
NOINLINE void restore(Position& p, Move m) { unmake(p, {m}); }
NOINLINE Key canonical_key(const Position& p) { return canonical_valid(p).position.key(); }
NOINLINE Key hashed(const Position& p) { return search_hash(p.key()); }

using Clock = std::chrono::steady_clock;
Key checksum = 0;
template<class F> void measure(const char* label, F run, Key units = 1) {
    auto timed = [&](int n) {
        const auto start = Clock::now();
        Key sum = 0;
        for (int i = 0; i < n; ++i) sum += run(i);
        const auto end = Clock::now();
        checksum += sum;
        return std::chrono::duration<double>(end-start).count();
    };
    int n = 16;
    while (timed(n) < 0.025 && n < (1 << 26)) n *= 2;
    std::cout << ",\"" << label << "\":[";
    for (int i = 0; i < 7; ++i) {
        const double seconds = timed(n);
        std::cout << (i ? "," : "") << n * double(units) / seconds;
    }
    std::cout << "]";
}

void bench(const char* text) {
    Position p = parse_position(text);
    std::array<Position, 16> roots;
    std::array<Moves, 16> lists;
    std::array<Move, 256> selected;
    for (int i = 0; i < 16; ++i) {
        roots[i] = Symmetry(i).transform(p);
        generate(roots[i], lists[i]);
        if (!lists[i].count) throw std::invalid_argument("terminal benchmark");
    }
    // Cycle over action choices and orientations without RNG or division in the timed loop.
    for (int i = 0; i < 256; ++i) {
        Move m = lists[0].data[i % lists[0].count];
        selected[i] = Symmetry(i & 15).transform(m);
    }
    const auto nodes = perft(Match(p, graph), 3).total.nodes;
    std::cout << "{\"position\":\"" << notation(p) << "\",\"actions\":" << lists[0].count
              << ",\"nodes\":" << nodes;
    Moves scratch;
    measure("generate", [&](int i) {
        const int n = enumerate(roots[i & 15], scratch);
        return n + scratch.data[n-1].code;
    });
    measure("make_undo", [&](int i) {
        auto& root = roots[i & 15];
        const Move m = selected[i & 255];
        const Key key = push(root, m);
        restore(root, m);
        return key;
    });
    for (int i = 0; i < 16; ++i)
        if (!(roots[i] == Symmetry(i).transform(p))) throw std::logic_error("benchmark undo");
    measure("copy_make", [&](int i) {
        auto q = roots[i & 15];
        return push(q, selected[i & 255]);
    });
    measure("canonical", [&](int i) { return canonical_key(roots[i & 15]); });
    measure("pack_hash", [&](int i) { return hashed(roots[i & 15]); });
    measure("perft", [&](int i) {
        return perft(Match(roots[i & 15], graph), 3).total.nodes;
    }, nodes);
    std::cout << "}\n";
}
} // namespace

int main(int argc, char** argv) try {
#ifdef NDEBUG
    const bool release = true;
#else
    const bool release = false;
#endif
    if (!release || argc < 2) throw std::invalid_argument("use Release and supply position(s)");
    std::cout << "{\"position_bytes\":" << sizeof(Position) << ",\"move_bytes\":" << sizeof(Move)
              << ",\"undo_bytes\":" << sizeof(Undo) << ",\"moves_bytes\":" << sizeof(Moves)
              << ",\"match_bytes\":" << sizeof(Match) << "}\n";
    for (int i = 1; i < argc; ++i) bench(argv[i]);
    std::cout << "{\"checksum\":\"" << hex(checksum, 16) << "\"";
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS mem{};
    if (GetProcessMemoryInfo(GetCurrentProcess(), &mem, sizeof(mem)))
        std::cout << ",\"peak_working_set\":" << mem.PeakWorkingSetSize;
#endif
    std::cout << "}\n";
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 2;
}
