#pragma once
#include "position.hpp"
#include <charconv>
#include <string>

namespace morris {
inline int point(std::string_view s) {
    for (int i = 0; i < 24; ++i)
        if (s == coordinates[i]) return i;
    throw std::invalid_argument("unknown coordinate");
}
inline Move parse_move(std::string_view s) {
    const auto x = s.find('x');
    const int victim = x == s.npos ? none : point(s.substr(x + 1));
    s = s.substr(0, x);
    if (s.size() == 2) return Move::encode(none, point(s), victim);
    if (s.size() == 5 && s[2] == '-')
        return Move::encode(point(s.substr(0, 2)), point(s.substr(3)), victim);
    throw std::invalid_argument("expected d7 or a4-a7 with optional xb6");
}
inline std::string notation(Move m) {
    m = Move::decode(m.code);
    std::string s;
    if (!m.placement()) { s += coordinates[m.from()]; s += '-'; }
    s += coordinates[m.to()];
    if (m.capture()) { s += 'x'; s += coordinates[m.victim()]; }
    return s;
}
inline Key number(std::string_view s, int base = 10) {
    if (s.empty()) throw std::invalid_argument("missing number");
    Key k;
    const auto end = s.data() + s.size();
    auto result = std::from_chars(s.data(), end, k, base);
    if (result.ec != std::errc{} || result.ptr != end)
        throw std::invalid_argument("invalid unsigned integer");
    return k;
}
inline std::string hex(Key value, int width) {
    std::string out(width, '0');
    while (width) {
        out[--width] = "0123456789abcdef"[value & 15];
        value >>= 4;
    }
    if (value) throw std::overflow_error("hex width");
    return out;
}
inline std::string notation(const Position& p) {
    p.validate();
    return hex(p.stones[0], 6) + "/" + hex(p.stones[1], 6) + "/" +
           char('0' + p.hand[0]) + char('0' + p.hand[1]) + "/" + (p.side ? "b" : "w");
}
inline Position parse_position(std::string_view s) {
    if (s == "start") return {};
    if (s.starts_with("0x") && s.size() == 18) return Position::unpack(number(s.substr(2), 16));
    if (s.size() != 18 || s[6] != '/' || s[13] != '/' || s[16] != '/' ||
        (s[17] != 'b' && s[17] != 'w'))
        throw std::invalid_argument("expected 000000/000000/99/w or 0x plus 16 hex digits");
    Position p{{Mask(number(s.substr(0, 6), 16)), Mask(number(s.substr(7, 6), 16))},
               {std::uint8_t(number(s.substr(14, 1))), std::uint8_t(number(s.substr(15, 1)))},
               std::uint8_t(s[17] == 'b')};
    p.validate();
    return p;
}
} // namespace morris
