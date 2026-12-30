#pragma once
#include "coordinates.hpp"
#include "engine/symmetry.hpp"
#include <algorithm>
#include <array>
#include <string>
#include <vector>

// The adapter orders masks in row order, not M1's ring order.
namespace mtb {
using namespace morris;
using U64 = std::uint64_t;
struct Sector {
    int h,k,a,b;
    int id() const { return ((10*h+k)*10+a)*10+b; }
    static Sector of(int n) { return {n/1000,n/100%10,n/10%10,n%10}; }
    bool supported() const {
        return h>=0 && k>=0 && a>=0 && b>=0 && h<=9 && k<=9 && a<=9 && b<=9 &&
               (h==k || h==k+1) && a+h>=3 && b+k>=3 && a+h<=9 && b+k<=9;
    }
    std::string file() const {
        return (h ? "placing_"+std::to_string(h)+"_"+std::to_string(k)+"_" : "moving_")+
               std::to_string(a)+"_"+std::to_string(b)+".mtb";
    }
};
inline Sector sector(const Position& p) {
    auto s=p.sector();
    return {s.hand,s.other_hand,s.us,s.them};
}

inline constexpr auto choose = [] {
    std::array<std::array<U64,25>,25> t{};
    for(int n=0;n<=24;++n) {
        t[n][0]=1;
        for(int i=1;i<=n;++i) t[n][i]=t[n-1][i-1]+t[n-1][i];
    }
    return t;
}();

// Transform a native mask to each row-order image with three byte lookups.
inline constexpr auto images = [] {
    std::array<std::array<std::array<Mask,256>,3>,16> t{};
    for(int g=0;g<16;++g) for(int r=0;r<3;++r) for(int x=1;x<256;++x) {
        int i=8*r+std::countr_zero(unsigned(x));
        t[g][r][x]=t[g][r][x & (x-1)] | bit(coordinates_map::native_to_egwy[Symmetry(g).point(i)]);
    }
    return t;
}();
inline Mask row(Mask m,int g=0) {
    const auto& t=images[g];
    return t[0][m&255] | t[1][(m>>8)&255] | t[2][m>>16];
}
inline Mask native(Mask x) {
    Mask m=0;
    while(x) m|=bit(coordinates_map::egwy_to_native[pop_first(x)]);
    return m;
}
struct Pair { Mask u,v; };
inline Pair normalize(const Position& p) {
    Pair best{board_mask,board_mask};
    for(int g=0;g<16;++g) {
        Mask u=row(p.us(),g);
        if(u>best.u) continue;
        Mask v=row(p.them(),g);
        if(u<best.u || v<best.v) best={u,v};
    }
    return best;
}
inline U64 colex(Mask u,Mask v) {
    // At square i there are i minus the lower occupied mover points free squares.
    U64 r=0;
    for(int j=1;v;++j) {
        int i=pop_first(v);
        r+=choose[i-std::popcount(u & (bit(i)-1))][j];
    }
    return r;
}
class Index {
    std::array<std::vector<Mask>,10> reps_;
    const std::vector<Mask>& reps(int a) {
        auto& list=reps_.at(a);
        if(list.empty()) {
            if(!a) { list.push_back(0); return list; }
            for(Mask u=bit(a)-1;u<=board_mask;) {
                Mask m=native(u);
                int g=1;
                while(g<16 && row(m,g)>=u) ++g;
                if(g==16) list.push_back(u);
                Mask low=u & (0u-u), next=u+low;
                u=next | ((next^u) >> (2+std::countr_zero(low)));
            }
        }
        return list;
    }
public:
    U64 size(Sector s) {
        if(!s.supported()) throw std::invalid_argument("unsupported sector");
        return reps(s.a).size()*choose[24-s.a][s.b];
    }
    U64 slot_valid(const Position& p) {
        const auto s=sector(p);
        Pair x=normalize(p);
        const auto& list=reps(s.a);
        auto it=std::lower_bound(list.begin(),list.end(),x.u);
        if(it==list.end() || *it!=x.u) throw std::logic_error("missing orbit");
        return (it-list.begin())*choose[24-s.a][s.b]+colex(x.u,x.v);
    }
    // May return an alias. Check slot_valid(p)==i for unique canonical sampling.
    Position inverse(Sector s,U64 i) {
        if(i>=size(s)) throw std::out_of_range("invalid slot");
        auto ways=choose[24-s.a][s.b];
        Mask u=reps(s.a)[i/ways],v=0;
        U64 r=i%ways;
        int n=24-s.a, k=s.b;
        for(int j=23;j>=0 && k;--j) if(!(u & bit(j))) {
            if(r>=choose[--n][k]) {
                r-=choose[n][k--];
                v|=bit(j);
            }
        }
        Position p;
        p.side=s.h!=s.k;
        p.stones[p.side]=native(u);
        p.stones[p.side^1]=native(v);
        p.hand[p.side]=std::uint8_t(s.h);
        p.hand[p.side^1]=std::uint8_t(s.k);
        p.validate();
        return p;
    }
};
} // namespace mtb
