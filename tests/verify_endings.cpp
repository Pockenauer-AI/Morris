// Forward certificate verifier, deliberately unaware of the reverse solver and its indices.
#include "engine/rules.hpp"
#include "engine/symmetry.hpp"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <limits>
#include <stdexcept>
using namespace morris;

namespace {
using Byte=std::uint8_t;
using Bytes=std::vector<Byte>;
using Path=std::filesystem::path;
using Clock=std::chrono::steady_clock;
void require(bool ok,const char* why) {
    if(!ok)throw std::runtime_error(why);
}
struct Proof {
    Bytes ranks,picks,reduced,outcomes;
    std::vector<std::uint32_t> row;
    std::vector<std::uint16_t> column;
    std::vector<Position> roots;
    std::vector<std::uint32_t> offset;
    std::uint64_t raw=0;
    int a=0,b=0;
    std::string name;
    static constexpr std::uint32_t empty=std::numeric_limits<std::uint32_t>::max();
    void read(Bytes& data,const Path& file) {
        require(std::filesystem::file_size(file)==roots.size(),"wrong stream length");
        data.resize(roots.size());
        std::ifstream in(file,std::ios::binary);
        require(bool(in.read(reinterpret_cast<char*>(data.data()),std::streamsize(data.size()))),"short read");
    }
};

struct Checks {
    // Enumerate masks by integer value and canonicalize through M1, independently
    // of the solver's combinatorial ranks, point maps and orbit weights.
    std::vector<Mask> sets[2];
    std::vector<unsigned short> id;
    Proof files[2][2];
    Checks():id(1u<<24,65535) {
        for(Mask mask=0;mask<=board_mask;++mask) {
            int k=std::popcount(mask);
            if(k!=3&&k!=4)continue;
            auto& v=sets[k-3];
            id[mask]=static_cast<unsigned short>(v.size());
            v.push_back(mask);
        }
        require(sets[0].size()==2024&&sets[1].size()==10626,"set counts");
    }
    void load(int a,int b,const Path& dir) {
        auto& f=files[a-3][b-3];
        f.a=a;f.b=b;
        f.name=std::to_string(10*a+b);
        const auto& left=sets[a-3];
        const auto& right=sets[b-3];
        f.row.resize(left.size(),Proof::empty);
        for(auto x:left) {
            bool minimum=true;
            for(int s=1;s<16&&minimum;++s)minimum=Symmetry(s).transform_mask(x)>=x;
            if(!minimum)continue;
            const auto base=std::uint32_t(f.offset.size());
            f.row[id[x]]=base;
            f.offset.resize(f.offset.size()+right.size(),Proof::empty);
            for(auto y:right) {
                if(x&y)continue;
                Position p{{x,y},{0,0},0};
                if(canonical(p).position!=p)continue;
                f.offset[base+id[y]]=std::uint32_t(f.roots.size());
                f.roots.push_back(p);
                int fixes=0;
                for(int s=0;s<16;++s)fixes+=Symmetry(s).transform(p)==p;
                require(fixes&&16%fixes==0,"invalid stabilizer");
                f.raw+=16/fixes;
            }
        }
        const auto rightCount=[b](std::uint64_t n) {
            return b==3?n*(n-1)*(n-2)/6:n*(n-1)*(n-2)*(n-3)/24;
        };
        require(f.raw==left.size()*rightCount(24-a),"physical orbit coverage");
        f.read(f.ranks,dir/(f.name+".rank"));
        f.read(f.picks,dir/(f.name+".pick"));
        f.read(f.reduced,dir/(f.name+".reduced"));
        f.read(f.outcomes,dir/(f.name+".outcome"));
    }
    static int value(Byte b) {return b<128?int(b):int(b)-256;}
    static int utility(int v) {return v>0?1000-v:v<0?-1000-v:0;}
    void check_sector(Proof& f) {
        std::uint64_t edges=0,terminal=0,images=0;
        for(std::size_t i=0;i<f.roots.size();++i) {
            Position p=f.roots[i];
            Moves list;
            generate(p,list);
            const int v=value(f.ranks[i]),j=f.picks[i];
            require(!v||(v>0?v%2==0:v%2==-1),"rank parity");
            require(f.outcomes[i]==(v>0?2:v<0?0:1),"WDL code");
            if(list.count==0) {
                ++terminal;
                require(j==255&&v==-1&&f.reduced[i]==2&&status(p)==Status::blocked_loss,"terminal label");
            } else {
                require(j<list.count,"ordinal overflow");
                int opt=-1,which=-1,fast=1000;
                for(int k=0;k<list.count;++k) {
                    const auto m=list.data[k];
                    ++edges;
                    auto u=make(p,m);
                    int child=0,code=0;
                    const int a=p.total(p.side),b=p.total(p.side^1);
                    require(a==f.b-int(m.capture())&&b==f.a,"material change");
                    if(a==2) {
                        require(status(p)==Status::material_loss,"capture sink");
                        child=-1;code=2;
                    } else {
                        require(a>=3&&a<=4&&b>=3&&b<=4,"outside domain");
                        const auto& g=files[a-3][b-3];
                        auto q=canonical_relative(p);
                        auto base=g.row.at(id[q.us]);
                        require(base!=Proof::empty,"unseen mover");
                        const auto index=g.offset.at(base+id[q.them]);
                        require(index<g.ranks.size(),"unseen successor");
                        child=value(g.ranks[index]);
                        code=g.reduced[index];
                        require((child==-1)==(status_valid(p)==Status::blocked_loss),"unresolved terminal");
                    }
                    unmake(p,u);
                    const int option=child>0?-1-child:child<0?1-child:0;
                    if(utility(option)>utility(opt)) {opt=option;which=k;}
                    if(code>=2)fast=std::min(fast,2*(code-2)+2);
                    if(v<0)require(child>0&&child<-v,"losing continuation does not decrease rank");
                    if(v==0)require(child>=0,"undetected winning option");
                    if(k==j)require(option==v,"selected move misses rank");
                }
                require(opt==v&&which==j,"Bellman optimum or tie break");
                const int code=f.reduced[i];
                const int recovered=code>=2?-1-2*(code-2):code==1?0:fast;
                require(recovered==v,"loss-only reconstruction");
            }
            // Every color and restored policy image, including images related
            // by stabilizers. Group action preserves the entire legal set.
            for(int s=0;s<16;++s) {
                const Symmetry t(s);
                Position q=t.transform(p);
                for(int side=0;side<2;++side) {
                    if(side) {std::swap(q.stones[0],q.stones[1]);q.side=1;}
                    Moves restored;
                    generate(q,restored);
                    require(restored.count==list.count,"restored degree");
                    if(list.count) {
                        const Move action=t.transform(list.data[j]);
                        require(std::find(restored.begin(),restored.end(),action)!=restored.end(),"restored action");
                        Position child=q;
                        make(child,action);
                        Position expected=p;
                        make(expected,list.data[j]);
                        require(child.us()==t.transform_mask(expected.us())&&
                                child.them()==t.transform_mask(expected.them()),"restored successor");
                    }
                    ++images;
                }
            }
        }
        std::cout<<"{\"sector\":\""<<f.name<<"\",\"literal\":"<<2*f.raw<<",\"checks\":"<<images
                 <<",\"terminal\":"<<terminal<<",\"classes\":"<<f.roots.size()<<",\"turns\":"<<edges<<"}\n";
    }
    void verify(const Path& dir,int stop) {
        const auto t=Clock::now();
        for(int a:{3,4})for(int b:{3,4})if(a+b<=stop+5)load(a,b,dir);
        for(int a:{3,4})for(int b:{3,4})if(a+b<=stop+5)check_sector(files[a-3][b-3]);
        std::cout<<"{\"seconds\":"<<std::chrono::duration<double>(Clock::now()-t).count()<<"}\n";
    }
};
}
int main(int argc,char** argv) try {
    require(argc==3,"verify_endings <directory> <1, 2 or 3>");
    const int limit=std::stoi(argv[2]);
    require(limit>=1&&limit<=3,"level");
    Checks checker;
    checker.verify(argv[1],limit);
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"rejected: "<<e.what()<<'\n';
    return 1;
}
