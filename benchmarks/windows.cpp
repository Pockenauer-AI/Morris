// Cost of producing unique native input/target tuples, without writing a dataset.
#include "tablebase/reader.hpp"
#include <chrono>
#include <iostream>
#include <random>
#include <algorithm>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#endif

using namespace mtb;
using Clock=std::chrono::steady_clock;
int main(int argc,char** argv) try {
    if(argc!=2) throw std::invalid_argument("window_bench DB");
    U64 checksum=0;
    for(int id:{33,44,99,1089}) {
        Reader db(argv[1],32);
        auto s=mtb::Sector::of(id);
        const auto n=db.index.size(s);
        // 64 separated windows. One per equal-size stratum, no overlap.
        const U64 width_window=std::min(n/64,U64(16384));
        std::vector<U64> offsets;
        std::mt19937_64 rng(73091);
        for(int i=0;i<64;++i) offsets.push_back(n*i/64+rng()%(n/64-width_window+1));
        std::vector<double> latency;
        U64 count=0;
        std::cout<<"{\"id\":"<<id<<",\"physical\":"<<64*width_window<<",\"rates\":[";
        for(int rep=-1;rep<5;++rep) {
            db.reset();
            U64 accepted=0;
            auto begin=Clock::now();
            for(auto start:offsets) {
                auto t=Clock::now();
                for(U64 i=start;i<start+width_window;++i) {
                    const auto p=db.index.inverse(s,i);
                    if(db.index.slot_valid(p)!=i) continue;
                    auto r=db.raw(s,i);
                    require(bool(r),r.error);
                    checksum+=p.key() ^ U64(r.raw);
                    ++accepted;
                }
                if(rep>=0) latency.push_back(std::chrono::duration<double,std::micro>(Clock::now()-t).count());
            }
            double seconds=std::chrono::duration<double>(Clock::now()-begin).count();
            if(rep<0) count=accepted;
            else {
                if(accepted!=count || !accepted) throw std::runtime_error("inconsistent window count");
                std::cout<<(rep?",":"")<<accepted/seconds;
            }
        }
        std::sort(latency.begin(),latency.end());
        U64 peak=0;
#ifdef _WIN32
        PROCESS_MEMORY_COUNTERS pm{};
        if(GetProcessMemoryInfo(GetCurrentProcess(),&pm,sizeof pm)) peak=pm.PeakWorkingSetSize;
#endif
        std::cout<<"],\"unique\":"<<count<<",\"p50_us\":"<<latency[159]<<",\"p95_us\":"<<latency[303]
                 <<",\"window\":"<<width_window<<",\"peak_bytes\":"<<peak
                 <<",\"checksum\":"<<checksum<<"}\n"<<std::flush;
    }
} catch(Fault f) { std::cerr<<teacher::messages[int(f.code)]<<"\n"; return 1; }
catch(const std::exception& e) { std::cerr<<e.what()<<"\n"; return 1; }
