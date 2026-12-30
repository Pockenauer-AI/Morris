// Independent graph solve. This target links neither a table reader nor a codec.
#include "engine/rules.hpp"
#include "engine/symmetry.hpp"
#include <chrono>
#include <fstream>
#include <iostream>
#include <unordered_map>
#include <vector>
#include <algorithm>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#endif

using namespace morris;
using Id=std::uint32_t;
using Score=std::int16_t; // +d+1 win, -d-1 loss. Zero initially unknown.
static void check(bool ok) {
    if(!ok) throw std::logic_error("retrograde invariant");
}
struct Graph {
    std::vector<Id> begin,parents,degree;
    explicit Graph(Id n):begin(n+1),degree(n) {}

    template<class Edges> void build(Edges edges) {
        edges([&](Id p,Id child) {
            ++begin[child+1];
            ++degree[p];
        });
        for(std::size_t i=1;i<begin.size();++i) begin[i]+=begin[i-1];
        parents.resize(begin.back());
        auto cursor=begin;
        edges([&](Id p,Id child) { parents[cursor[child]++]=p; });
        for(Id p=0;p<degree.size();++p) check(cursor[p]==begin[p+1]);
    }

    std::vector<Score> solve() const {
        auto remaining=degree;
        std::vector<Score> values(degree.size());
        std::vector<Id> queue;
        queue.reserve(degree.size());
        for(Id p=0;p<degree.size();++p) if(!degree[p]) {
            values[p]=-1;
            queue.push_back(p);
        }
        // FIFO visits resolved vertices in nondecreasing distance. Parallel
        // arcs contribute once to the degree and once to the reverse list each.
        for(std::size_t i=0;i<queue.size();++i) {
            const Id child=queue[i];
            const Score v=values[child];
            check(std::abs(v)<32767 && (!i || std::abs(values[queue[i-1]])<=std::abs(v)));
            for(Id j=begin[child];j<begin[child+1];++j) {
                Id p=parents[j];
                if(values[p]) continue;
                if(v<0) values[p]=Score(1-v);
                else if(!--remaining[p]) values[p]=Score(-1-v);
                else continue;
                queue.push_back(p);
            }
        }
        return values;
    }
};
static void cyclic_examples() {
    // 0 terminal. 1 has a self-loop and a winning exit. 2/3 are a closed cycle.
    // 4 can escape a loss into that cycle. 5 has duplicate losing choices.
    // 7 delays a loss via 6. 8 has two winning distances.
    const std::vector<std::vector<Id>> adj{{},{1,0},{3},{2},{1,3},{1,1},{5},{1,6},{7,0}};
    Graph g(Id(adj.size()));
    g.build([&](auto add) {
        for(Id p=0;p<adj.size();++p) for(auto c:adj[p]) add(p,c);
    });
    check(g.solve()==std::vector<Score>{-1,2,0,0,0,-3,4,-5,2});
}
static Key role_key(const Position& p) {
    const auto r=canonical_relative(p);
    return Key(r.us) | (Key(r.them)<<24);
}

int main(int argc,char** argv) try {
    auto start=std::chrono::steady_clock::now();
    cyclic_examples();
    if(argc==1) { std::cout<<"cyclic graphs passed\n"; return 0; }
    if(argc!=2) throw std::invalid_argument("retro [output.bin]");
    std::vector<Mask> sets;
    for(int a=0;a<24;++a) for(int b=0;b<a;++b) for(int c=0;c<b;++c)
        sets.push_back(bit(a)|bit(b)|bit(c));
    std::vector<Position> reps;
    std::unordered_map<Key,Id> ids;
    ids.reserve(170000);
    Key raw=0,turns=0;
    for(Mask u:sets) for(Mask v:sets) if(!(u&v)) {
        Position p{{u,v},{0,0},0};
        ++raw;
        Moves moves; generate_valid(p,moves);
        turns+=moves.count;
        if(canonical_valid(p).position==p) {
            check(ids.emplace(p.key(),Id(reps.size())).second);
            reps.push_back(p);
        }
    }
    const Id terminal=Id(reps.size());
    check(raw==2691920 && terminal==169626 && turns==147661920);
    Graph graph(terminal+1);
    auto edges=[&](auto add) {
        for(Id i=0;i<terminal;++i) {
            Position p=reps[i];
            Moves list;
            generate(p,list);
            check(list.count>=54);
            for(auto m:list) {
                auto u=make(p,m);
                if(m.capture()) {
                    check(p.total(p.side)==2 && status(p)==Status::material_loss);
                    add(i,terminal);
                } else {
                    check(p.total(p.side)==3 && p.total(p.side^1)==3 &&
                          p.phase()==Phase::fly && status(p)==Status::ongoing);
                    add(i,ids.at(role_key(p)));
                }
                unmake(p,u);
            }
        }
    };
    graph.build(edges);
    auto value=graph.solve();
    // Independently back up every resolved and unresolved vertex once.
    std::vector<int> best(terminal,-40000), worst(terminal);
    std::vector<bool> draw(terminal);
    edges([&](Id p,Id c) {
        if(value[c]<0) best[p]=std::max(best[p],int(value[c]));
        else if(!value[c]) draw[p]=true;
        else worst[p]=std::max(worst[p],int(value[c]));
    });
    std::ofstream out(argv[1],std::ios::binary);
    Key frequencies[3]{},weighted[3]{};
    int win=0,loss=0;
    for(Id i=0;i<terminal;++i) {
        int expected=best[i]>-40000 ? 1-best[i] : draw[i] ? 0 : -1-worst[i];
        check(expected==value[i]);
        int category=(expected>0)-(expected<0)+1;
        ++frequencies[category];
        int stabilizer=0;
        for(int g=0;g<16;++g) stabilizer+=Symmetry(g).transform(reps[i])==reps[i];
        check(stabilizer && 16%stabilizer==0);
        weighted[category]+=16/stabilizer;
        win=std::max(win,expected-1);
        loss=std::max(loss,-expected-1);
        const auto key=reps[i].key();
        out.write(reinterpret_cast<const char*>(&key),8);
        out.write(reinterpret_cast<const char*>(&value[i]),2);
    }
    out.close();
    check(bool(out) && weighted[0]+weighted[1]+weighted[2]==raw);
    auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    Key peak=0;
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS pm{};
    if(GetProcessMemoryInfo(GetCurrentProcess(),&pm,sizeof pm)) peak=pm.PeakWorkingSetSize;
#endif
    std::cout<<"{\"raw\":"<<raw<<",\"turns\":"<<turns<<",\"representatives\":"<<terminal
             <<",\"arcs\":"<<graph.parents.size()<<",\"terminal_arcs\":"<<graph.parents.size()-graph.begin[terminal]
             <<",\"canonical_WDL\":["<<frequencies[2]<<","<<frequencies[1]<<","<<frequencies[0]
             <<"],\"raw_WDL\":["<<weighted[2]<<","<<weighted[1]<<","<<weighted[0]
             <<"],\"max_win\":"<<win<<",\"max_loss\":"<<loss<<",\"seconds\":"<<seconds
             <<",\"peak_bytes\":"<<peak<<"}\n";
} catch(const std::exception& e) { std::cerr<<e.what()<<"\n"; return 1; }
