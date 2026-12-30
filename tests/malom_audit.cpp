// Compare the Standard DD adapter with the teacher-free solution and MTB1.
// Optional synthetic writer is restricted to ignored scratch and always labeled.
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#include "tablebase/malom.hpp"
#include "tablebase/reader.hpp"
#include "engine/notation.hpp"
#include <iostream>
#include <chrono>
#include <unordered_map>
#include <unordered_set>
#include <iomanip>
#include <random>
using namespace morris;
using Clock=std::chrono::steady_clock;
namespace fs=std::filesystem;
using Solution=std::unordered_map<Key,int>;

void ensure(bool ok,const std::string& msg) { if(!ok) throw std::runtime_error(msg); }
double elapsed(Clock::time_point t) { return std::chrono::duration<double>(Clock::now()-t).count(); }
uint64_t peak() {
    PROCESS_MEMORY_COUNTERS c{};
    GetProcessMemoryInfo(GetCurrentProcess(),&c,sizeof(c));
    return c.PeakWorkingSetSize;
}
Solution load() {
    std::ifstream input("build/teacher/three.bin",std::ios::binary);
    Solution solution;
    for(int i=0;i<169626;++i) {
        auto k=mtb::integer<Key>(input);
        int score=std::bit_cast<int16_t>(mtb::integer<uint16_t>(input));
        auto p=Position::unpack(k);
        ensure(!p.side && mtb::sector(p).id()==33 && canonical(p).position==p && solution.emplace(k,score).second,"solver file");
    }
    return solution;
}
int score(const Solution& solution,const Position& p) {
    if(p.total(p.side)<3) return -1;
    auto r=canonical_relative(p);
    return solution.at(r.us+(Key(r.them)<<24));
}
void synthetic(malom::Reader& db,const Solution& solution) {
    std::ofstream out("build/m2b/synthetic/std_3_3_0_0.sec2",std::ios::binary);
    int h[16]={2,3,12};
    out.write(reinterpret_cast<char*>(h),64);
    for(int i=0;i<210140;++i) {
        auto p=db.inverse(3300,i);
        auto c=canonical(p);
        int v=score(solution,p), r=(v>0?299:v<0?-299:0),d=v?std::abs(v)-1:0;
        if(c.position!=p) {
            r=0;
            auto& t=malom::transforms;
            d=-1-int(std::find(std::begin(t),std::end(t),c.map.id)-t);
        }
        unsigned word=(r&4095)+((d&4095)<<12);
        out.write(reinterpret_cast<char*>(&word),3);
    }
    int z=0;
    out.write(reinterpret_cast<char*>(&z),4);
    ensure(bool(out),"synthetic write");
}
void three(const fs::path& dir,mtb::Reader& eg,bool fake) {
    auto t=Clock::now();
    auto solution=load();
    malom::Reader db(dir,4);
    if(fake) synthetic(db,solution);
    uint64_t redirects=0,turns=0,opt=0,progress=0,preferred=0;
    std::vector<malom::Choice> actions;
    for(int i=0;i<210140;++i) {
        auto p=db.inverse(3300,i);
        auto row=db.probe(p);
        int v=score(solution,p);
        if(row.error || row.first!=i || row.slot!=db.index(canonical(p).position) ||
            row.wdl!=(v>0)-(v<0) || row.dtm!=std::abs(v)-1 || (!v && row.rank!=0))
            throw std::runtime_error("physical slot "+std::to_string(i)+" "+notation(p));
        redirects+=row.first!=row.slot;
    }
    for(auto [k,v]:solution) {
        auto p=Position::unpack(k);
        malom::Record root;
        auto e=eg.query(p);
        auto status=db.rank(k,root,actions);
        if(!e || status!=teacher::Error::ok || e.wdl!=root.wdl || e.dtm!=root.dtm)
            throw std::runtime_error("root "+notation(p)+" "+teacher::messages[int(status)]);
        for(auto& a:actions) {
            auto q=p;
            make(q,Move::decode(a.move));
            int child=score(solution,q);
            auto egchild=q.total(q.side)<3?teacher::terminal():eg.query(q);
            int w=(child<0)-(child>0), d=child?std::abs(child):-1;
            bool safe=w==root.wdl, fast=safe && d==root.dtm;
            if(!egchild || -egchild.wdl!=w || egchild.dtm!=(child?d-1:-1) ||
               a.wdl!=w || a.dtm!=d || bool(a.safe)!=safe || (a.strong==0)!=fast || (a.ultra==0)!=fast)
                throw std::runtime_error("action "+notation(p)+" "+std::to_string(a.move));
            ++turns; opt+=safe; progress+=fast; preferred+=a.ultra==0;
        }
    }
    ensure(redirects==40514 && turns==9304570,"coverage");
    std::cout<<"{\"synthetic\":"<<(fake?"true":"false")<<",\"families\":"<<solution.size()
             <<",\"physical\":210140,\"aliases\":"<<redirects<<",\"turns\":"<<turns<<",\"safe\":"<<opt
             <<",\"strong\":"<<progress<<",\"preferred\":"<<preferred<<",\"errors\":0,\"peak\":"<<peak()
             <<",\"seconds\":"<<elapsed(t)<<"}\n";
}

// Preserve replay provenance and map M2A's canonical egwy7 slot IDs back
// to positions. Movement color and all geometric maps vary deterministically.
void samples(mtb::Reader& eg) {
    std::unordered_map<Key,Key> replay;
    std::ifstream games("build/teacher/results/diff.bin.witness.bin",std::ios::binary);
    Position p;
    while(games.peek()!=EOF) {
        if(p.total(p.side)>=3) replay.emplace((Key(mtb::sector(p).id())<<32)|eg.index.slot_valid(p),p.key());
        auto m=mtb::integer<uint16_t>(games);
        if(m==65535) p=Position{};
        else p=successor(p,Move::decode(m));
    }
    ensure(replay.size()==70959,"witness receipts");
    std::ifstream in("build/teacher/results/diff.bin",std::ios::binary);
    std::ofstream out("build/m2b/families.txt");
    std::mt19937 rng(632811);
    Key prev=0;
    int count=0;
    while(in.peek()!=EOF) {
        Key id=mtb::integer<Key>(in);
        ensure(id>prev,"duplicate family");
        prev=id;
        int s=int(id>>32);
        p=eg.index.inverse(mtb::Sector::of(s),uint32_t(id));
        if(replay.contains(id)) p=Position::unpack(replay.at(id));
        else {
            if(s<100 && (rng()&1)) { std::swap(p.stones[0],p.stones[1]); p.side=1; }
            p=Symmetry(rng()%16).transform(p);
        }
        ensure(((Key(mtb::sector(p).id())<<32)|eg.index.slot_valid(p))==id,"bad inversion");
        out<<malom::sector_id(p.sector())<<' '<<p.key()<<' '<<replay.contains(id)<<'\n';
        ++count;
    }
    ensure(count==324440 && out.good(),"sample");
    std::cout<<"{\"families\":"<<count<<",\"replay\":"<<replay.size()<<"}\n";
}

int main(int argc,char** argv) try {
    ensure(argc==4,"task malom egwy");
    std::string op=argv[1];
    mtb::Reader eg(argv[3],8);
    if(op=="samples") samples(eg);
    else if(op=="synthetic") three("build/m2b/synthetic",eg,true);
    else if(op=="three") three(argv[2],eg,false);
    else return 2;
} catch(teacher::Error e) { std::cerr<<teacher::messages[int(e)]; return 1; }
catch(mtb::Fault f) { std::cerr<<teacher::messages[int(f.code)]; return 1; }
catch(const std::exception& e) { std::cerr<<e.what(); return 1; }
