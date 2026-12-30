// Independent forward verifier. No solver code, teacher, distance hints or graph files.
#include "engine/rules.hpp"
#include "engine/symmetry.hpp"
#include <iostream>
#include <fstream>
#include <filesystem>
#include <unordered_map>
#include <vector>

using namespace morris;
using Bytes=std::vector<unsigned char>;
constexpr unsigned n=169626;
static void check(bool valid,const char* why) {
    if(!valid) throw std::runtime_error(why);
}
static Bytes read(std::filesystem::path path,std::size_t count) {
    check(std::filesystem::file_size(path)==count,"wrong length");
    Bytes out(count);
    std::ifstream in(path,std::ios::binary);
    check(bool(in.read(reinterpret_cast<char*>(out.data()),std::streamsize(count))),"short read");
    return out;
}
static int field(const Bytes& b,unsigned i,unsigned width) {
    const unsigned s=i*width, j=s/8;
    unsigned word=b[j];
    if(s%8+width>8) word|=unsigned(b[j+1])<<8;
    return (word>>(s%8))&((1U<<width)-1);
}
static int val(unsigned char v) { return v>=128?int(v)-256:int(v); }
static int quality(int x) { return x>0?100-x:x<0?-100-x:0; }
static int backed(int x) { return x>0?-1-x:x<0?1-x:0; }
static Key index_key(const Position& p) {
    auto t=canonical_relative(p);
    return Key(t.us)|(Key(t.them)<<24);
}

int main(int argc,char** argv) try {
    if(argc!=2) throw std::invalid_argument("certify_three <artifact directory>");
    std::filesystem::path dir(argv[1]);
    const Bytes values=read(dir/"values.packed",n),policy=read(dir/"six.packed",(n*6+7)/8),
        losses=read(dir/"nibbles.packed",n/2),weak=read(dir/"exceptions.packed",n);
    check((policy.back()>>4)==0,"nonzero padding");
    std::vector<Mask> sets;
    std::unordered_map<Key,unsigned> ids;
    std::vector<Position> reps;
    for(int a=2;a<24;++a)for(int b=1;b<a;++b)for(int c=0;c<b;++c)
        sets.push_back(bit(a)|bit(b)|bit(c));
    for(auto a:sets)for(auto b:sets)if(!(a&b)) {
        Position p{{a,b},{0,0},0};
        if(canonical(p).position==p) {
            check(ids.emplace(p.key(),unsigned(reps.size())).second,"duplicate");
            reps.push_back(p);
        }
    }
    check(ids.size()==n,"domain");
    unsigned edges=0,sinks=0,draws=0,exceptions=0;
    std::vector<Move> moves,compact;
    for(unsigned i=0;i<n;++i) {
        auto p=reps[i];
        const int v=val(values[i]),j=field(policy,i,6);
        check((!v || (v>0 && v<=26 && v%2==0) ||
                        (v<=-3 && v>=-27 && v%2!=0)),"illegal signed rank");
        check(field(losses,i,4)==(!v?14:v>0?0:(-v-1)/2),"nibble");
        Moves list;
        generate(p,list);
        check(list.count>=54 && j<list.count && weak[i]<list.count,"ordinal");
        int best=-1,which=-1,direct=-1,recovered=0;
        for(int k=0;k<list.count;++k) {
            const Move m=list.data[k];
            ++edges;
            Undo undo=make(p,m);
            int next=0;
            if(m.capture()) {
                check(status(p)==Status::material_loss && p.total(p.side)==2,"sink");
                next=-1;
                if(direct<0) direct=k;
                ++sinks;
            } else {
                check(status(p)==Status::ongoing && p.phase()==Phase::fly,"closure");
                const auto child=ids.at(index_key(p));
                next=val(values[child]);
                const int code=field(losses,child,4);
                if(code>0 && code<14 && (!recovered || recovered>2*code+2))
                    recovered=2*code+2;
            }
            unmake(p,undo);
            int score=backed(next);
            if(quality(score)>quality(best)) {best=score;which=k;}
        }
        check(best==v && which==j,"distance, optimality or ordered turn");
        if(v>0)check((direct>=0?2:recovered)==v,"nibble recovery");
        const int w=direct>=0?direct:weak[i];
        check((direct<0 || !weak[i]) && (v<0 ? w==0 : w==j),"WDL exception policy");
        draws+=v==0;
        exceptions+=weak[i]!=0;
        moves.push_back(list.data[j]);
        compact.push_back(list.data[w]);
    }
    check(edges==9304570 && sinks==217149 && draws==269,"edge coverage");
    // All images and both literal movers, including nontrivial stabilizers.
    unsigned restored=0;
    for(auto a:sets)for(auto b:sets)if(!(a&b)) {
        const auto c=canonical({{a,b},{0,0},0});
        const auto i=ids.at(c.position.key());
        const Move m=c.map.inverse().transform(moves[i]);
        const Move w=c.map.inverse().transform(compact[i]);
        for(unsigned char s=0;s<2;++s) {
            Position p{{s?b:a,s?a:b},{0,0},s};
            Moves list;
            generate(p,list);
            check(std::find(list.begin(),list.end(),m)!=list.end() &&
                  std::find(list.begin(),list.end(),w)!=list.end(),"restored action");
            make(p,m);
            int next=m.capture()?-1:val(values[ids.at(index_key(p))]);
            check(backed(next)==val(values[i]),"restored progress");
            ++restored;
        }
    }
    check(restored==5383840,"physical coverage");
    std::cout<<"certified "<<n<<" orbits, "<<edges<<" edges, "<<sinks<<" sinks, "
             <<restored<<" restored, "<<exceptions<<" exceptions\n";
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"rejected: "<<e.what()<<'\n';
    return 1;
}
