#include "tablebase/reader.hpp"
#include "engine/notation.hpp"
#include <iostream>
#include <unordered_map>
#include <chrono>
using namespace morris;

int main(int argc,char** argv) try {
    if(argc!=3) throw std::invalid_argument("compare_three DB three.bin");
    auto start=std::chrono::steady_clock::now();
    std::ifstream in(argv[2],std::ios::binary);
    if(!in || std::filesystem::file_size(argv[2])!=1696260) throw std::runtime_error("wrong solution size");
    std::unordered_map<Key,int> solution;
    for(int i=0;i<169626;++i) {
        auto key=mtb::integer<Key>(in);
        auto val=std::bit_cast<std::int16_t>(mtb::integer<std::uint16_t>(in));
        auto p=Position::unpack(key);
        if(mtb::sector(p).id()!=33 || p.side || canonical(p).position!=p ||
           !solution.emplace(key,val).second) throw std::runtime_error("solution record");
    }
    mtb::Reader db(argv[1],8);
    auto value=[&](Position p) {
        if(p.total(p.side)<3) return -1;
        if(p.side) { std::swap(p.stones[0],p.stones[1]); p.side=0; }
        return solution.at(canonical_valid(p).position.key());
    };
    Key states=0,turns=0,opt=0,progress=0,wdl=0,dtm=0,sets=0,aliases=0,alias_diff=0,backups=0;
    for(auto [key,v]:solution) {
        const auto p=Position::unpack(key);
        auto e=teacher::evaluate(db,p);
        if(!e.root) throw std::runtime_error("unavailable "+notation(p));
        wdl+=e.root.wdl!=((v>0)-(v<0));
        dtm+=e.root.dtm!=std::abs(v)-1;
        backups+=e.error!=teacher::Error::ok;
        bool mismatch=false;
        for(auto& a:e.actions) {
            Position child=p;
            make(child,a.move);
            int c=value(child);
            bool best=((v>0)-(v<0))==((c<0)-(c>0));
            bool fast=best && (!v || std::abs(c)+1==std::abs(v));
            mismatch|=a.best!=best || a.progress!=fast ||
                a.wdl!=(c<0)-(c>0) || a.dtm!=(c ? std::abs(c) : -1);
            ++turns;
            opt+=best;
            progress+=fast;
        }
        sets+=mismatch;
        ++states;
        if(wdl||dtm||sets||backups) {
            std::cerr<<"first mismatch "<<notation(p)<<" independent "<<v<<" raw "<<e.root.raw<<"\n";
            return 1;
        }
    }
    const auto s=mtb::Sector::of(33);
    const auto n=db.index.size(s);
    for(Key i=0;i<n;++i) {
        auto p=db.index.inverse(s,i);
        auto v=db.raw(s,i);
        if(!v) throw std::runtime_error("missing slot");
        if(db.index.slot_valid(p)!=i) {
            ++aliases;
            alias_diff+=v.raw!=std::abs(value(p));
        }
    }
    if(states!=169626 || turns!=9304570 || n-aliases!=states) throw std::runtime_error("domain");
    std::cout<<"{\"roots\":"<<states<<",\"turns\":"<<turns<<",\"optimal\":"<<opt
             <<",\"progress\":"<<progress<<",\"wdl_errors\":"<<wdl<<",\"distance_errors\":"<<dtm
             <<",\"set_errors\":"<<sets<<",\"bellman_errors\":"<<backups<<",\"aliases\":"<<aliases
             <<",\"alias_differences\":"<<alias_diff<<",\"seconds\":"
             <<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<"}\n";
    return alias_diff ? 1:0;
} catch(mtb::Fault f) { std::cerr<<teacher::messages[int(f.code)]<<"\n"; return 1; }
catch(const std::exception& e) { std::cerr<<e.what()<<"\n"; return 1; }
