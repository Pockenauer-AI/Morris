#pragma once
#include "engine/geometry.hpp"

// Coordinate conversion only. No database access or implied value coverage.
namespace morris::coordinates_map {
inline constexpr std::array<int, 24> egwy_to_native{
    1,2,3, 9,10,11, 17,18,19, 0,8,16, 20,12,4, 23,22,21, 15,14,13, 7,6,5
};
inline constexpr auto native_to_egwy = [] {
    std::array<int, 24> result{};
    for (int i = 0; i < 24; ++i) result[egwy_to_native[i]] = i;
    return result;
}();
} // namespace morris::coordinates_map
