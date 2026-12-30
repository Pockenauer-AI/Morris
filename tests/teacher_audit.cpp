// Read-only sector census, reference comparison and exhaustive-child sample checks.
#include "tablebase/reader.hpp"
#include "engine/notation.hpp"
#include "engine/history.hpp"
#include <iostream>
#include <random>
#include <chrono>
#include <map>
#include <unordered_set>
#include <numeric>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#endif

extern "C" {
void* ref_open(const char*);
void ref_close(void*);
int ref_probe(void*,unsigned,unsigned,int,int,std::uint64_t*,char*);
int ref_moves(unsigned,unsigned,int,int,int*);
}

using namespace morris;
using mtb::Reader;
using mtb::U64;
using S=mtb::Sector;
static void check(bool ok,const char* why) { if(!ok) throw std::runtime_error(why); }
struct Ref {
    void* ptr;
    explicit Ref(const char* root):ptr(ref_open(root)) { check(ptr!=nullptr,"reference init"); }
    ~Ref() { ref_close(ptr); }
};

// Convert independently of the fast native adapter, spelling out row order.
constexpr int squares[]{1,2,3,9,10,11,17,18,19,0,8,16,20,12,4,23,22,21,15,14,13,7,6,5};
static Mask row_order(Mask m) {
    Mask r=0;
    for(int i=0;i<24;++i) if(m&bit(squares[i])) r|=bit(i);
    return r;
}
static void compare(Reader& db,Ref& ref,const Position& p,bool actions) {
    Mask u=row_order(p.us()),v=row_order(p.them());
    int h=p.hand[p.side],k=p.hand[p.side^1];
    U64 out[4]{};
    char file[64]{};
    auto r=db.query(p);
    int rc=ref_probe(ref.ptr,u,v,h,k,out,file);
    if(rc || !r || (p.total(p.side)>=3 &&
       (r.raw!=int(out[1]) || r.slot!=out[0] || mtb::Sector::of(r.sector).file()!=file)) ||
       r.wdl!=int(out[2])-1 || r.dtm!=(out[3]==65535 ? -1:int(out[3])) ||
       (status(p)!=Status::ongoing && (r.wdl!=-1 || r.dtm!=0))) {
        std::cerr<<notation(p)<<" upstream rc "<<rc<<" "<<file<<" "<<out[0]<<" "<<out[1]
                 <<" ours "<<teacher::messages[int(r.error)]<<" "<<r.sector<<" "<<r.slot<<" "<<r.raw<<"\n";
        throw std::runtime_error("reference mismatch");
    }
    if(!actions) return;
    int a[384*3];
    int n=ref_moves(u,v,h,k,a);
    Moves list;
    generate(p,list);
    auto point=[](int x){return x<0 ? none : squares[x];};
    bool ok=n==list.count;
    for(int i=0;ok && i<n;++i) {
        auto m=Move::encode(point(a[3*i]),point(a[3*i+1]),point(a[3*i+2]));
        auto it=std::find(list.data,list.data+list.count,m);
        ok=it!=list.data+list.count;
        if(ok) *it=list.data[--list.count];
    }
    if(!ok) throw std::runtime_error("legal actions "+notation(p));
}

struct Stats {
    U64 total=0,moves=0,place=0,slide=0,fly=0,win=0,draw=0,loss=0,unique=0,high=0,many=0,
        takes=0,transition=0,blocked=0,black=0,orbits=0,color=0,top=0;
    void record(const Position& p,teacher::Result v) {
        ++total;
        place+=p.phase()==Phase::place; slide+=p.phase()==Phase::slide; fly+=p.phase()==Phase::fly;
        win+=v.wdl==1; loss+=v.wdl==-1; draw+=v.wdl==0;
        high+=v.dtm>=50;
        top=std::max(top,U64(std::max(v.dtm,0)));
        black+=p.side;
        transition+=p.hand[0]+p.hand[1]==1;
        blocked+=status(p)==Status::blocked_loss;
    }
    void print() const {
        std::cout<<"\"n\":"<<total<<",\"place\":"<<place<<",\"slide\":"<<slide<<",\"fly\":"<<fly
             <<",\"W\":"<<win<<",\"D\":"<<draw<<",\"L\":"<<loss<<",\"black\":"<<black
             <<",\"at_least_50\":"<<high<<",\"longest\":"<<top<<",\"last_place\":"<<transition
             <<",\"blocked\":"<<blocked<<",\"actions\":"<<moves<<",\"unique_best\":"<<unique
             <<",\"has_capture\":"<<takes<<",\"at_least_40_moves\":"<<many
             <<",\"geometric\":"<<orbits<<",\"color\":"<<color;
    }
};
static void backup(Reader& db,const Position& p,Stats& stats) {
    auto e=teacher::evaluate(db,p);
    if(e.error!=teacher::Error::ok) {
        std::cerr<<notation(p)<<" "<<teacher::messages[int(e.error)]<<" root "<<e.root.raw;
        for(auto& a:e.actions) if(!a.child) std::cerr<<" missing "<<a.child.sector;
        std::cerr<<"\n";
        throw std::runtime_error("incomplete or inconsistent backup");
    }
    stats.record(p,e.root);
    if(e.actions.empty()) { check(status(p)!=Status::ongoing,"terminal"); return; }
    int preserve=0,progress=0;
    bool capture=false;
    for(auto& a:e.actions) {
        capture|=a.move.capture();
        int w=-a.child.wdl;
        check(a.child && w<=e.root.wdl && w==a.wdl,"perspective");
        bool optimal=w==e.root.wdl;
        bool fast=optimal && (!w || e.root.dtm==a.child.dtm+1);
        check(optimal==a.best && fast==a.progress,"optimal sets");
        if(optimal && w) check(w*(a.child.dtm+1-e.root.dtm)>=0,"distance inequality");
        if(fast && w==1) check(a.child.dtm<e.root.dtm,"win fails progress");
        if(!w) check(a.dtm==-1,"fabricated distance");
        preserve+=optimal;
        progress+=fast;
    }
    check(preserve>0 && progress>0,"no witness");
    stats.unique+=preserve==1;
    stats.takes+=capture;
    stats.many+=e.actions.size()>=40;
    stats.moves+=e.actions.size();
}
static Key family(Reader& db,const Position& p) {
    return (U64(mtb::sector(p).id())<<32)|db.index.slot_valid(p);
}
static void other_color(Position& p) {
    std::swap(p.stones[0],p.stones[1]);
    p.side^=1;
}

int main(int argc,char** argv) try {
    if(argc<3) throw std::invalid_argument("teacher_audit DB scan|diff|bellman [quota] [sector ID or -1] [family output] [maxima input]");
    auto start=std::chrono::steady_clock::now();
    std::string op=argv[2];
    bool diff=op=="diff",scan=op=="scan";
    check(scan||diff||op=="bellman","mode");
    auto quota=argc>3 ? std::stoull(argv[3]) : (diff ? 550ull:300ull);
    check(quota<=5000 && quota>0,"quota");
    int filter=argc>4 ? std::stoi(argv[4]) : -1;
    std::ifstream maxima;
    if(argc>6) {
        maxima.open(argv[6]);
        check(bool(maxima),"maxima input");
    }
    Reader db(argv[1],32);
    unsigned seed=diff ? 20261230:20261231;
    std::mt19937_64 rng(seed);
    std::map<int,std::vector<Position>> replay;
    std::unordered_set<Key> seen;
    Stats stats;
    U64 attempted=0,witnessed=0,games=0,synthetic=0,targets=0;
    if(diff && filter<0) {
        // The game number, ply and seed reproduce each prefix. Family IDs
        // discard all later symmetry and color duplicates before reporting.
        std::ofstream witnesses;
        if(argc>5) witnesses.open(std::string(argv[5])+".witness.bin",std::ios::binary);
        for(int i=0;i<1000;++i) {
            Match game;
            ++games;
            while(game.plies()<512) {
                const auto p=game.position();
                if(p.total(p.side)>=3 && seen.insert(family(db,p)).second)
                    replay[mtb::sector(p).id()].push_back(p);
                if(game.result()!=Status::ongoing) break;
                Moves list; generate(p,list);
                Move m=list.data[rng()%list.count];
                if(argc>5) witnesses.write(reinterpret_cast<const char*>(&m.code),2);
                game.push_generated(m);
            }
            if(argc>5) witnesses.write("\xff\xff",2); // reserved v1 move bit
        }
        if(argc>5) { witnesses.close(); check(bool(witnesses),"cannot save replay witnesses"); }
        Ref ref(argv[1]);
        for(auto text:{"start","000006/10a000/00/w","000001/000e00/11/w","0000aa/000055/00/w","000006/000000/77/w",
                       "04040a/10a100/55/w","100006/000e00/66/w","900006/000f00/55/w",
                       "800006/10a100/00/w","000f00/900006/01/b","800016/10a100/00/w"}) {
            auto p=parse_position(text);
            compare(db,ref,p,true);
            if(p.total(p.side)>=3) { Stats test; backup(db,p,test); }
        }
        for(int i=0;i<24;++i) compare(db,ref,successor(Position{},Move::encode(none,i)),true);
    }
    U64 count=0,slots=0,blocks=0,escapes=0,canonical=0;
    std::vector<U64> histogram(65536);
    std::cout<<"{\"mode\":\""<<op<<"\",\"seed\":"<<seed<<",\"rows\":{";
    for(int id=0;id<=9999;++id) {
        const S s=S::of(id);
        if(!s.supported() || (filter>=0 && id!=filter)) continue;
        if(count++) std::cout<<",";
        auto n=db.index.size(s);
        slots+=n;
        std::cout<<"\""<<id<<"\":[";
        if(scan) {
            U64 totals[3]{},maxi=0;
            int high=0;
            db.scan(s,[&](const mtb::Table& t,U64 base,const auto& bytes) {
                if(!base) { blocks+=t.blocks; escapes+=t.esc.size(); }
                for(std::size_t j=0;j<bytes.size();++j) {
                    int v=t.value(base+j,bytes[j]);
                    ++histogram[v];
                    ++totals[v==0 ? 1 : v%2 ? 2 : 0];
                    if(v>high) { high=v; maxi=base+j; }
                }
            });
            std::cout<<n<<","<<totals[0]<<","<<totals[1]<<","<<totals[2]<<","<<high<<","<<maxi;
        } else {
            auto before=stats.total, beforeW=stats.win,beforeD=stats.draw, beforeL=stats.loss;
            std::vector<Position> sample;
            U64 reached=0;
            if(diff) {
                sample=std::move(replay[id]);
                reached=sample.size();
                witnessed+=reached;
            }
            // Sample inverse slots, including stabilizers, then deduplicate canonical
            // families. Bounded attempts avoid endless loops in tiny sectors.
            U64 budget=std::min(n,quota*5);
            for(U64 t=0;t<budget && sample.size()<quota+reached;++t) {
                ++attempted;
                auto p=db.index.inverse(s,n<=quota*5 ? t : rng()%n);
                if(!s.h && rng()%2) other_color(p);
                p=Symmetry(int(rng()%16)).transform(p);
                if(!seen.insert(family(db,p)).second) continue;
                sample.push_back(p);
                ++synthetic;
            }
            if(!diff && filter<0 && maxima.is_open()) {
                // Optional maxima provided by a preceding complete physical scan.
                U64 idx;
                int sid;
                check(bool(maxima>>sid>>idx) && sid==id,"wrong maxima file");
                auto p=db.index.inverse(s,idx);
                if(seen.insert(family(db,p)).second) { sample.push_back(p); ++targets; }
            }
            check(!sample.empty(),"empty sector");
            std::vector<std::pair<U64,Position>> sorted;
            for(auto p:sample) sorted.emplace_back(db.index.slot_valid(p),p);
            std::sort(sorted.begin(),sorted.end(),[](auto& a,auto& b){return a.first<b.first;});
            Ref ref(argv[1]);
            for(auto [slot,p]:sorted) {
                if(diff) {
                    auto r=db.query(p);
                    compare(db,ref,p,true);
                    stats.record(p,r);
                    if((stats.total%16)==1) {
                        for(int g=1;g<16;++g) {
                            auto q=Symmetry(g).transform(p);
                            if(q==p) continue;
                            check(db.index.slot_valid(q)==slot,"geometric alias");
                            compare(db,ref,q,false);
                            ++stats.orbits;
                        }
                    }
                    if(!s.h) {
                        other_color(p);
                        check(db.index.slot_valid(p)==slot,"color alias");
                        compare(db,ref,p,false);
                        ++stats.color;
                    }
                } else backup(db,p,stats);
            }
            std::cout<<stats.total-before<<","<<stats.win-beforeW<<","<<stats.draw-beforeD<<","
                     <<stats.loss-beforeL<<","<<reached;
            canonical+=sample.size();
        }
        std::cout<<"]";
        if(count%50==0) std::cerr<<op<<" sectors "<<count<<" roots "<<stats.total<<"\n";
    }
    check(count==(filter<0 ? 546 : 1),"sector count");
    if(filter<0) check(slots==27860711107ULL,"slot total");
    std::cout<<"},\"sectors\":"<<count<<",\"slots\":"<<slots<<",";
    if(scan) {
        std::cout<<"\"blocks\":"<<blocks<<",\"overflow\":"<<escapes<<",\"raw_histogram\":[";
        while(histogram.back()==0) histogram.pop_back();
        for(std::size_t i=0;i<histogram.size();++i) std::cout<<(i?",":"")<<histogram[i];
        std::cout<<"],";
    } else {
        check(canonical==seen.size() && canonical==stats.total,"duplicate");
        if(argc>5) {
            std::vector<Key> ids(seen.begin(),seen.end());
            std::sort(ids.begin(),ids.end());
            std::ofstream out(argv[5],std::ios::binary);
            out.write(reinterpret_cast<const char*>(ids.data()),ids.size()*sizeof(Key));
            out.close();
            check(bool(out),"family output");
        }
        std::cout<<"\"witnessed\":"<<witnessed<<",\"games\":"<<games<<",\"synthetic\":"<<synthetic
                 <<",\"max_targets\":"<<targets<<",\"quota\":"<<quota<<",\"attempts\":"<<attempted<<",";
        stats.print();
        std::cout<<",";
    }
    U64 peak=0;
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS pm{};
    if(GetProcessMemoryInfo(GetCurrentProcess(),&pm,sizeof pm)) peak=pm.PeakWorkingSetSize;
#endif
    std::cout<<"\"peak_bytes\":"<<peak<<",\"seconds\":"
             <<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<"}\n";
} catch(mtb::Fault f) { std::cerr<<"failure "<<teacher::messages[int(f.code)]<<"\n"; return 1; }
catch(const std::exception& e) { std::cerr<<e.what()<<"\n"; return 1; }
