// Separate binary for unmodified upstream sources. See build/egwy/LICENSE.
// No M1 rules, coordinates or indexing are used in this translation unit.
#include <morris/packed.hpp>
#include <cstring>

using namespace morris;
#ifdef _WIN32
#define EXTERN extern "C" __declspec(dllexport)
#else
#define EXTERN extern "C"
#endif

EXTERN void* ref_open(const char* root) try { return new PackedTablebase(root); }
catch (...) { return nullptr; }
EXTERN void ref_close(PackedTablebase* db) { delete db; }

EXTERN int ref_probe(PackedTablebase* db, Bits us, Bits them, int h, int k,
                     std::uint64_t* out, char* name) try {
    Position p{us, them, std::uint8_t(h), std::uint8_t(k)};
    int a = popcount(us), b = popcount(them);
    if ((us & them) || ((us|them) & ~kFull) || h < 0 || k < 0 ||
        h > k + 1 || h < k || h + a > 9 || k + b > 9 || k + b < 3 || h + a < 2)
        return -2;
    const auto file = h ? placing_table_name(h,k,a,b) : moving_table_name(a,b);
    std::memcpy(name, file.c_str(), file.size()+1);
    auto slot = Subspace(a,b).index_of(us,them);
    auto raw = db->lookup(p);
    out[0] = slot;
    out[1] = raw;
    out[2] = is_win(raw) ? 2 : is_loss(raw) ? 0 : 1;
    out[3] = raw ? plies(raw) : 65535;
    return 0;
} catch (...) { return -1; }

EXTERN int ref_moves(Bits us, Bits them, int h, int k, int* actions) {
    Position p{us,them,std::uint8_t(h),std::uint8_t(k)};
    if (is_lost(p)) return 0;
    Move moves[kMaxMoves];
    int n = generate_moves(p,moves);
    for (int i=0;i<n;++i) {
        auto m = moves[i];
        *actions++ = m.from;
        *actions++ = m.to;
        *actions++ = m.remove;
    }
    return n;
}
EXTERN void ref_geometry(Bits* adj, Bits* mills, int* maps) {
    for (auto x : kAdjacent) *adj++ = x;
    for (auto x : kMillMask) *mills++ = x;
    for (const auto& map : kSymPerm) for (int x : map) *maps++ = x;
}
