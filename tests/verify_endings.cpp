// Forward certificate verifier, deliberately unaware of the reverse solver and its indices.
#include "engine/rules.hpp"
#include "engine/symmetry.hpp"
#include <bit>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <limits>
#include <stdexcept>
#include <cstdio>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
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
    std::vector<Mask> leaders;
    // One bit per possible column and one directory entry per 64 columns.
    // Stream the roots in native mask order without keeping millions of boards.
    std::vector<std::uint64_t> present;
    std::vector<std::uint32_t> before;
    std::uint32_t size=0;
    std::uint64_t raw=0;
    int a=0,b=0;
    std::string name;
    static constexpr std::uint32_t empty=std::numeric_limits<std::uint32_t>::max();
    void read(Bytes& data,const Path& file) {
        require(std::filesystem::file_size(file)==size,"wrong stream length");
        data.resize(size);
        std::ifstream in(file,std::ios::binary);
        require(bool(in.read(reinterpret_cast<char*>(data.data()),std::streamsize(data.size()))),"short read");
    }
    std::uint32_t index(std::uint32_t pos) const {
        const auto mask=std::uint64_t(1)<<(pos%64);
        const auto word=present.at(pos/64);
        require((word&mask)!=0,"nonrepresentative successor");
        return before[pos/64]+std::popcount(word&(mask-1));
    }
};

struct Checks {
    // Optional forward comparison stream. Only explicit fields cross the pipe.
    // Six little-endian board bytes, signed rank, legal count, first best ordinal,
    // then (move low byte, high byte, signed parent action rank) for each turn.
    bool stream=false;
    Bytes buffer;
    void flush() {
        if(buffer.empty())return;
        require(std::fwrite(buffer.data(),1,buffer.size(),stdout)==buffer.size(),"comparison pipe");
        buffer.clear();
    }
    void append(std::uint32_t x,int n) {
        for(int i=0;i<n;++i)buffer.push_back(Byte(x>>(8*i)));
    }
    std::ostream& log() const {return stream?std::cerr:std::cout;}
    // Enumerate masks by integer value and canonicalize through M1, independently
    // of the solver's combinatorial ranks, point maps and orbit weights.
    std::vector<Mask> sets[3];
    std::vector<unsigned short> id;
    Proof files[3][3];
    Checks():id(1u<<24,65535) {
        for(Mask mask=0;mask<=board_mask;++mask) {
            int k=std::popcount(mask);
            if(k<3||k>5)continue;
            auto& v=sets[k-3];
            id[mask]=static_cast<unsigned short>(v.size());
            v.push_back(mask);
        }
        require(sets[0].size()==2024&&sets[1].size()==10626&&sets[2].size()==42504,"set counts");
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
            const auto base=std::uint32_t(f.leaders.size()*right.size());
            f.row[id[x]]=base;
            f.leaders.push_back(x);
            f.present.resize((base+right.size()+63)/64,0);
            for(auto y:right) {
                if(x&y)continue;
                Position p{{x,y},{0,0},0};
                if(canonical(p).position!=p)continue;
                const auto k=base+id[y];
                f.present[k/64]|=std::uint64_t(1)<<(k%64);
                int fixes=0;
                for(int s=0;s<16;++s)fixes+=Symmetry(s).transform(p)==p;
                require(fixes&&16%fixes==0,"invalid stabilizer");
                f.raw+=16/fixes;
            }
        }
        for(const auto word:f.present) {
            f.before.push_back(f.size);
            f.size+=std::popcount(word);
        }
        const auto rightCount=[b](std::uint64_t n) {
            std::uint64_t c=1;
            for(int j=1;j<=b;++j)c=c*(n-j+1)/j;
            return c;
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
        const auto& right=sets[f.b-3];
        std::uint32_t i=0;
        for(std::size_t word=0;word<f.present.size();++word)
        for(auto bits=f.present[word];bits;bits&=bits-1,++i) {
            const auto kslot=std::uint32_t(word*64+std::countr_zero(bits));
            require(f.index(kslot)==i,"rank directory");
            Position p{{f.leaders.at(kslot/right.size()),right[kslot%right.size()]},{0,0},0};
            Moves list;
            generate(p,list);
            const int v=value(f.ranks[i]),j=f.picks[i];
            if(stream) {
                if(buffer.size()>=256*1024)flush();
                require(list.count<256,"stream degree");
                append(p.us(),3);append(p.them(),3);
                buffer.push_back(Byte(v));buffer.push_back(Byte(list.count));buffer.push_back(Byte(j));
            }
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
                        require(a>=3&&a<=5&&b>=3&&b<=5,"outside domain");
                        const auto& g=files[a-3][b-3];
                        auto q=canonical_relative(p);
                        require(!g.row.empty(),"unloaded material sector");
                        auto base=g.row.at(id[q.us]);
                        require(base!=Proof::empty,"unseen mover");
                        const auto index=g.index(base+id[q.them]);
                        require(index<g.ranks.size(),"unseen successor");
                        child=value(g.ranks[index]);
                        code=g.reduced[index];
                        require((child==-1)==(status_valid(p)==Status::blocked_loss),"unresolved terminal");
                    }
                    unmake(p,u);
                    const int option=child>0?-1-child:child<0?1-child:0;
                    if(stream) {
                        require(option>=-127&&option<=127,"stream action rank");
                        append(m.code,2);buffer.push_back(Byte(option));
                    }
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
        require(i==f.size&&images==32ull*f.size,"incomplete coverage");
        if(stream)flush();
        log()<<"{\"sector\":\""<<f.name<<"\",\"literal\":"<<2*f.raw<<",\"checks\":"<<images
                 <<",\"terminal\":"<<terminal<<",\"classes\":"<<f.size<<",\"turns\":"<<edges<<"}\n";
    }
    void verify(const Path& dir,int stop) {
        const auto t=Clock::now();
        for(int a:{3,4,5})for(int b:{3,4,5}) {
            const int layer=std::max(a,b)==5?std::min(a,b)+1:a+b-5;
            if(layer<=stop)load(a,b,dir);
        }
        // Check the two ends of the order first so corruption fixtures fail fast.
        check_sector(files[0][0]);
        for(int a:{5,4,3})for(int b:{5,4,3}) {
            auto& f=files[a-3][b-3];
            if(a+b>6&&!f.ranks.empty())check_sector(f);
        }
        if(stream)require(std::fflush(stdout)==0,"flush pipe");
        log()<<"{\"seconds\":"<<std::chrono::duration<double>(Clock::now()-t).count()<<"}\n";
    }
};
}
int main(int argc,char** argv) try {
    require(argc==3||(argc==4&&std::string(argv[3])=="--stream"),
            "verify_endings <directory> <level 1..6> [--stream]");
    const int limit=std::stoi(argv[2]);
    require(limit>=1&&limit<=6,"level");
    Checks checker;
    checker.stream=argc==4;
#ifdef _WIN32
    if(checker.stream)require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"binary output mode");
#endif
    checker.verify(argv[1],limit);
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"rejected: "<<e.what()<<'\n';
    return 1;
}
