#include "tablebase/reader.hpp"
#include <chrono>
#include <cmath>
#include <iostream>
#include <random>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#endif

using namespace morris;
using Clock=std::chrono::steady_clock;
using mtb::U64;
using mtb::Reader;
using teacher::Result;
static U64 checksum=0;

static U64 check(Result v) {
    if(!v) throw std::runtime_error(std::string("lookup failed: ")+teacher::messages[int(v.error)]);
    return U64(v.raw+1);
}
static U64 peak() {
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS pm{};
    if(GetProcessMemoryInfo(GetCurrentProcess(),&pm,sizeof pm)) return pm.PeakWorkingSetSize;
#endif
    return 0;
}
static double quantile(std::vector<double>& x,double q) {
    std::sort(x.begin(),x.end());
    return x.at(std::size_t(std::ceil(q*x.size()))-1);
}

// Each repetition visits the same prebuilt keys. Optional reset clears native
// blocks and handles, never OS file cache. Each timed call contributes a latency.
template<class F> void measure(Reader& db,const char* task,U64 units,int calls,F run,
                               bool reset=true,int repeats=5,int batch=1) {
    std::vector<double> latency,rates;
    latency.reserve(std::size_t(repeats)*calls);
    mtb::Statistics total;
    for(int rep=0;rep<repeats;++rep) {
        if(reset) db.reset();
        else db.stats={};
        auto start=Clock::now();
        for(int i=0;i<calls;++i) {
            auto t=Clock::now();
            checksum+=run(i);
            latency.push_back(std::chrono::duration<double,std::micro>(Clock::now()-t).count());
        }
        auto elapsed=std::chrono::duration<double>(Clock::now()-start).count();
        rates.push_back(double(units)*calls/elapsed);
        total.hits+=db.stats.hits;
        total.misses+=db.stats.misses;
        total.opens+=db.stats.opens;
        total.bytes+=db.stats.bytes;
    }
    std::cout<<"{\"task\":\""<<task<<"\",\"batch\":"<<batch<<",\"calls\":"<<calls
             <<",\"units\":"<<units<<",\"rates\":[";
    for(std::size_t i=0;i<rates.size();++i) std::cout<<(i?",":"")<<rates[i];
    std::cout<<"],\"p50_us\":"<<quantile(latency,.50)<<",\"p95_us\":"<<quantile(latency,.95)
             <<",\"hits\":"<<total.hits<<",\"misses\":"<<total.misses<<",\"opens\":"<<total.opens
             <<",\"decoded\":"<<total.bytes<<",\"peak_bytes\":"<<peak()<<"}\n"<<std::flush;
}

int main(int argc,char** argv) try {
    if(argc!=3) throw std::invalid_argument("teacher_bench DB MiB");
    const unsigned budget=unsigned(std::stoul(argv[2]));
    Reader db(argv[1],budget);
    constexpr int n=8192;
    constexpr int ids[]{33,34,44,57,67,78,89,99,1023,1056,1078,1089};
    constexpr unsigned seed=226201;
    std::mt19937_64 rng(seed);
    std::vector<Position> mixed,spread;
    std::vector<Key> keys;
    for(int i=0;i<n;++i) {
        auto setup=[&](int id) {
            auto s=mtb::Sector::of(id);
            auto p=db.index.inverse(s,rng()%db.index.size(s));
            return Symmetry(int(rng()%16)).transform(p);
        };
        mixed.push_back(setup(ids[rng()%std::size(ids)]));
        keys.push_back(mixed.back().key());
        spread.push_back(setup(99));
    }
    std::cout<<"{\"cache_mib\":"<<budget<<",\"seed\":"<<seed<<",\"sector_ids\":[";
    for(std::size_t i=0;i<std::size(ids);++i) std::cout<<(i?",":"")<<ids[i];
    std::cout<<"],\"zstd\":\""<<ZSTD_versionString()<<"\"}\n";
    if(budget==32) {
        measure(db,"first_mixed",1,n,[&](int i){return check(db.query(mixed[i]));},true,1);
        for(int i=0;i<n;++i) checksum+=db.index.slot_valid(mixed[i]);
        measure(db,"canonical",256,512,[&](int i) {
            U64 x=0;
            for(int j=0;j<256;++j) {
                auto p=mtb::normalize(mixed[(i*256+j)%n]);
                x+=p.u+p.v;
            }
            return x;
        });
        measure(db,"index",256,512,[&](int i) {
            U64 x=0;
            for(int j=0;j<256;++j) x+=db.index.slot_valid(mixed[(i*256+j)%n]);
            return x;
        });
        db.reset();
        for(int i=0;i<32;++i) checksum+=check(db.query(mixed[i]));
        measure(db,"warm",1,65536,[&](int i){return check(db.query(mixed[i%32]));},false);
        measure(db,"random_99",1,n,[&](int i){return check(db.query(spread[i]));});
        measure(db,"actions",1,512,[&](int i){
            auto e=teacher::evaluate(db,mixed[i]);
            if(e.error!=teacher::Error::ok) throw std::runtime_error("incomplete action labels");
            return e.actions.size()+check(e.root);
        });
        auto s=mtb::Sector::of(99);
        measure(db,"sequential_slots",4096,1024,[&](int i) {
            U64 sum=0;
            for(int j=0;j<4096;++j) sum+=check(db.raw(s,U64(i)*4096+j));
            return sum;
        });
        measure(db,"stream_bytes",db.index.size(s),1,[&](int) {
            U64 x=0;
            db.scan(s,[&](const auto&,auto,const auto& bytes){ x+=bytes.front(); });
            return x;
        },true,3);
    }
    measure(db,"mixed",1,n,[&](int i){return check(db.query(mixed[i]));});
    for(int size:{1,32,256,1024,8192}) {
        if(budget!=32 && size!=8192) continue;
        std::vector<Result> result(size);
        for(int mode=0;mode<3;++mode) {
            if(size==1 && mode>0) continue;
            const char* names[]{"input","sector","block"};
            measure(db,names[mode],size,n/size,[&](int i) {
                db.batch({keys.data()+i*size,std::size_t(size)},result,teacher::Order(mode));
                U64 sum=0;
                for(auto& row:result) sum+=check(row);
                return sum;
            },true,5,size);
        }
    }
    std::cout<<"{\"checksum\":"<<checksum<<",\"peak_bytes\":"<<peak()<<"}\n";
} catch(mtb::Fault f) { std::cerr<<teacher::messages[int(f.code)]<<"\n"; return 1; }
catch(const std::exception& e) { std::cerr<<e.what()<<"\n"; return 1; }
