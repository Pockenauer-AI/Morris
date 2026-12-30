#include "history.hpp"
#include "notation.hpp"
#include "perft.hpp"
#include "symmetry.hpp"
#include "tablebase/coordinates.hpp"
#include <iostream>

using namespace morris;
using std::cout;
using std::string_view;

namespace {
void counts(const Counts& c) {
    cout << "{\"nodes\":" << c.nodes << ",\"early\":" << c.early
         << ",\"captures\":" << c.captures << ",\"mills\":" << c.mills
         << ",\"doubles\":" << c.doubles << ",\"placements\":" << c.placements
         << ",\"slides\":" << c.slides << ",\"flights\":" << c.flights << "}";
}
void geometry() {
    cout << "{\"points\":[";
    for (int i = 0; i < 24; ++i) {
        if (i) cout << ',';
        cout << "{\"name\":\"" << coordinates[i] << "\",\"egwy7\":"
             << coordinates_map::native_to_egwy[i] << ",\"neighbors\":" << board.neighbors[i]
             << ",\"mills\":[" << board.through[i][0] << ',' << board.through[i][1] << "]}";
    }
    cout << "],\"maps\":[";
    for (int i = 0; i < 16; ++i) {
        if (i) cout << ',';
        cout << '[';
        for (int j = 0; j < 24; ++j) cout << (j ? "," : "") << Symmetry(i).point(j);
        cout << ']';
    }
    cout << "]}\n";
}
unsigned bounded(string_view s) {
    const auto value = number(s);
    if (value > 0xffffffffu) throw std::invalid_argument("number exceeds uint32");
    return unsigned(value);
}
Profile profile(string_view s) {
    if (s == "match") return human;
    if (s == "graph") return graph;
    auto i = s.find(',');
    if (i == s.npos) throw std::invalid_argument("profile must be graph, match or quiet,repeats");
    return {bounded(s.substr(0, i)), bounded(s.substr(i + 1))};
}
void inspect(const Match& game, bool show_moves) {
    constexpr string_view states[]{"ongoing","material_loss","blocked_loss","repetition","quiet"};
    constexpr string_view phases[]{"place","slide","fly"};
    const Position& p = game.position();
    const auto c = canonical(p);
    const auto r = p.sector();
    const auto status = game.result();
    cout << "{\"position\":\"" << notation(p) << "\",\"key\":\"0x" << hex(p.key(), 16)
         << "\",\"canonical\":\"" << notation(c.position) << "\",\"map\":" << c.map.id
         << ",\"sector\":[" << r.us << ',' << r.them << ',' << r.hand << ',' << r.other_hand
         << "],\"phase\":\"" << (status == Status::material_loss ? "terminal" : phases[int(p.phase())])
         << "\",\"status\":\"" << states[int(status)] << "\",\"quiet\":" << game.quiet()
         << ",\"occurrences\":" << game.occurrences();
    if (show_moves) {
        Moves list;
        if (status == Status::ongoing) generate(p, list);
        cout << ",\"moves\":[";
        bool comma = false;
        for (auto m : list) {
            if (comma) cout << ',';
            Position child = p;
            make(child, m);
            cout << "{\"turn\":\"" << notation(m) << "\",\"code\":" << m.code
                 << ",\"child\":\"" << notation(child) << "\"}";
            comma = true;
        }
        cout << ']';
    }
    cout << "}\n";
}
} // namespace

int main(int argc, char** argv) try {
    if (argc == 1 || string_view(argv[1]) == "--help") {
        cout << "morris geometry | inspect | validate | serialize | moves | perft DEPTH\n"
             << "  [--pos start|WWWWWW/BBBBBB/99/w|0xHEX16] [--profile graph|match|Q,R]\n"
             << "  [--play d7 ...] [--divide] [--leaf]\n";
        return 0;
    }
    const string_view cmd = argv[1];
    if (cmd == "geometry" && argc == 2) { geometry(); return 0; }
    const bool count = cmd == "perft";
    if (!count && cmd != "inspect" && cmd != "validate" && cmd != "serialize" && cmd != "moves")
        throw std::invalid_argument("unknown command");
    int i = 2;
    auto next = [&]() -> string_view {
        if (i >= argc) throw std::invalid_argument("missing argument");
        return argv[i++];
    };
    const auto depth = count ? bounded(next()) : 0;
    if (depth > 64) throw std::invalid_argument("depth exceeds 64");
    bool divide = false, leaf = false;
    Position p;
    Profile rules = graph;
    std::vector<Move> moves;
    while (i < argc) {
        const auto arg = next();
        if (arg == "--pos") p = parse_position(next());
        else if (arg == "--profile") rules = profile(next());
        else if (arg == "--divide" && count) divide = true;
        else if (arg == "--leaf" && count) leaf = true;
        else if (arg == "--play") {
            moves.push_back(parse_move(next()));
            while (i < argc && !string_view(argv[i]).starts_with("--"))
                moves.push_back(parse_move(next()));
        } else throw std::invalid_argument("unknown option");
    }
    Match game(p, rules);
    for (auto m : moves) game.play(m);
    if (!count) {
        inspect(game, cmd == "moves");
    } else {
        const auto result = perft(game, int(depth), leaf, divide);
        cout << "{\"total\":";
        counts(result.total);
        cout << ",\"divide\":{";
        bool comma = false;
        for (auto& [m, sub] : result.divide) {
            if (comma) cout << ',';
            cout << '"' << notation(m) << "\":";
            counts(sub);
            comma = true;
        }
        cout << "}}\n";
    }
} catch (const std::exception& e) {
    std::cerr << "morris: " << e.what() << '\n';
    return 2;
}
