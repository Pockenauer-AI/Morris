#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#include "tablebase/malom.hpp"
#include "tablebase/index.hpp"
#include <iostream>
#include <random>
#include <chrono>
#include <fstream>
using namespace morris;
using Clock=std::chrono::steady_clock;
using malom::Reader;
static Key checksum=0;
double since(Clock::time_point t) { return std::chrono::duration<double>(Clock::now()-t).count(); }
int valid(malom::Record v) {
    if(v.error) throw std::runtime_error(teacher::messages[v.error]);
    return v.absolute+300;
}
template<class F> void measure(Reader& db,const char* name,int calls,int batch,F run,int reps=3) {
    std::vector<double> times;
    auto c=db.stats();
    std::cout<<"{\"task\":\""<<name<<"\",\"batch\":"<<batch<<",\"calls\":"<<calls<<",\"rates\":[";
    for(int r=0;r<reps;++r) {
        auto start=Clock::now();
        for(int i=0;i<calls;++i) {
            auto t=Clock::now();
            checksum+=run(i);
            times.push_back(since(t)*1e6);
        }
        std::cout<<(r?",":"")<<double(calls)*batch/since(start);
    }
    auto d=db.stats();
    std::sort(times.begin(),times.end());
    PROCESS_MEMORY_COUNTERS pm{};
    GetProcessMemoryInfo(GetCurrentProcess(),&pm,sizeof(pm));
    std::cout<<"],\"p50_us\":"<<times[times.size()/2]<<",\"p95_us\":"<<times[times.size()*95/100]
        <<",\"hits\":"<<d.hits-c.hits<<",\"reads\":"<<d.reads-c.reads<<",\"opens\":"<<d.opens-c.opens
        <<",\"requested_bytes\":"<<d.bytes-c.bytes<<",\"handles\":"<<d.handles<<",\"peak\":"<<pm.PeakWorkingSetSize<<"}\n"<<std::flush;
}
int main(int argc,char** argv) try {
    if(argc!=3) return 2;
    const int mib=std::stoi(argv[2]);
    auto t=Clock::now();
    Reader db(argv[1],mib);
    std::cout<<"{\"open_ms\":"<<since(t)*1000<<",\"mib\":"<<mib<<",\"seed\":226201}\n";
    constexpr int n=8192,ids[]={33,34,44,57,67,78,89,99,1023,1056,1078,1089};
    std::mt19937_64 rng(226201);
    mtb::Index idx;
    std::vector<Position> mixed,spread;
    std::vector<Key> keys;
    auto sample=[&](int id) {
        auto s=mtb::Sector::of(id);
        auto p=idx.inverse(s,rng()%idx.size(s));
        return Symmetry(int(rng()%16)).transform(p);
    };
    for(int i=0;i<n;++i) {
        mixed.push_back(sample(ids[rng()%std::size(ids)]));
        keys.push_back(mixed.back().key());
        spread.push_back(sample(99));
    }
    measure(db,"first_mixed",n,1,[&](int i){return valid(db.probe(mixed[i]));},1);
    measure(db,"mixed",n,1,[&](int i){return valid(db.probe(mixed[i]));});
    if(mib==32) {
        measure(db,"normalize",512,256,[&](int i){
            Key sum=0;
            for(int j=0;j<256;++j) {
                auto p=canonical_relative(mixed[(i*256+j)%n]);
                sum+=p.us+p.them;
            }
            return sum;
        });
        measure(db,"index",512,256,[&](int i){
            Key sum=0;
            for(int j=0;j<256;++j) sum+=db.index(mixed[(i*256+j)%n]);
            return sum;
        });
        measure(db,"warm_32_mixed",65536,1,[&](int i){return valid(db.probe(mixed[i%32]));});
        measure(db,"hot_32_same_sector",65536,1,[&](int i){return valid(db.probe(spread[i%32]));});
        measure(db,"random_99",n,1,[&](int i){return valid(db.probe(spread[i]));});
        std::vector<malom::Choice> a;
        measure(db,"actions",512,1,[&](int i){
            malom::Record v;
            auto e=db.rank(keys[i],v,a);
            if(e!=teacher::Error::ok) {
                std::cerr<<keys[i]<<" "<<teacher::messages[int(e)]<<"\n";
                throw std::runtime_error("action error");
            }
            return a.size()+valid(v);
        });
        measure(db,"open_probe_12",1200,1,[&](int i){
            int id=ids[i%12];
            return valid(db.probe(db.inverse((id%100)*100+id/100,0)));
        });
        Key unique=0;
        measure(db,"inverse_probe_99",256,4096,[&](int i){
            Key sum=0;
            for(int j=i*4096;j<(i+1)*4096;++j) {
                auto v=db.probe(db.inverse(9900,j));
                sum+=valid(v);
                unique+=v.slot==j;
            }
            return sum;
        });
        std::cout<<"{\"unique_per_pass\":"<<unique/3<<"}\n";
        std::vector<char> buf(1<<20);
        measure(db,"stream_MiB",1,256,[&](int i){
            std::ifstream in(std::filesystem::path(argv[1])/"std_9_9_0_0.sec2",std::ios::binary);
            Key sum=i;
            for(int j=0;j<256;++j) {
                if(!in.read(buf.data(),buf.size())) throw std::runtime_error("stream");
                sum+=buf.front();
            }
            return sum;
        });
    }
    for(int size:{32,256,1024,8192}) {
        if(size<8192 && mib!=32) continue;
        std::vector<malom::Record> rows(size);
        for(int m=0;m<3;++m) {
            const char* names[]={"input","sector","block"};
            measure(db,names[m],n/size,size,[&](int i){
                db.records({keys.data()+size*i,size_t(size)},rows,teacher::Order(m));
                Key sum=0;
                for(auto& row:rows) sum+=valid(row);
                return sum;
            });
        }
    }
    std::cout<<"{\"checksum\":"<<checksum<<"}\n";
} catch(teacher::Error e) {std::cerr<<teacher::messages[int(e)];return 1;}
catch(const std::exception& e) {std::cerr<<e.what();return 1;}
