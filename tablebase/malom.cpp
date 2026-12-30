// Independent reader for the pinned Standard DD layout. See MALOM_VALUE_SEMANTICS.md.
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#include "malom.hpp"
#include <cstdio>
#include <fstream>
#include <map>
#include <numeric>
#include <tuple>

namespace malom {
namespace {
constexpr int N=4096, stride=N*3;
constexpr auto binomial=[] {
    std::array<std::array<int,11>,25> t{};
    for(int n=0;n<=24;++n) {
        t[n][0]=1;
        for(int k=1;k<=n && k<=10;++k) t[n][k]=t[n-1][k-1]+t[n-1][k];
    }
    return t;
}();
void check(bool good,Error err=Error::corrupt) { if(!good) throw err; }
int low(int x) { return ((x&4095)^2048)-2048; }
int high(int x) { return low(x>>12); }
int sign(int x) { return (x>0)-(x<0); }
int word(const unsigned char* b) { return b[0]+256*b[1]+65536*b[2]; }
Record failed(Error e,int s=-1) { return {int(e),s}; }
struct Address { int slot; Mask a,b; };

// The first orbit is fixed by the least mover mask. Upstream overwrites
// its canonicalizer on symmetry collisions, in forward operation order.
struct Index {
    std::array<std::vector<Mask>,10> reps;
    Index() {
        for(Mask a=0;a<=board_mask;++a) {
            int n=std::popcount(a);
            if(n>9) continue;
            bool least=true;
            for(int i=1;i<16;++i)
                if(Symmetry(i).transform_mask(a)<a) { least=false; break; }
            if(least) reps[n].push_back(a);
        }
    }
    int size(int a,int b) const { return int(reps[a].size())*binomial[24-a][b]; }
    Address locate(Mask us, Mask them) const {
        Mask a=us,b=them;
        for(int i:transforms) {
            auto op=Symmetry(i).inverse();
            Mask candidate=op.transform_mask(us);
            if(candidate<=a) { a=candidate; b=op.transform_mask(them); }
        }
        return direct(a,b);
    }
    Address direct(Mask a,Mask b) const {
        int count=std::popcount(a);
        auto& v=reps[count];
        auto it=std::lower_bound(v.begin(),v.end(),a);
        check(it!=v.end() && *it==a);
        int rank=0,k=0;
        for(Mask bits=b;bits;bits&=bits-1) {
            int p=std::countr_zero(bits);
            rank+=binomial[p-std::popcount(a&(bit(p)-1))][++k];
        }
        return {int(it-v.begin())*binomial[24-count][k]+rank,a,b};
    }
    Position inverse(int id,int slot) const {
        int u=id/1000,v=id/100%10,h=id/10%10,j=id%10;
        check(slot>=0 && slot<size(u,v),Error::invalid);
        int width=binomial[24-u][v],rank=slot%width;
        Mask a=reps[u][slot/width],b=0;
        int n=24-u;
        for(int i=23;i>=0 && v;--i) if(!(a&bit(i))) {
            int c=binomial[--n][v];
            if(rank>=c) { b|=bit(i); rank-=c; --v; }
        }
        Position p;
        p.side=uint8_t(h!=j);
        p.stones[p.side]=a; p.stones[1-p.side]=b;
        p.hand[p.side]=uint8_t(h); p.hand[1-p.side]=uint8_t(j);
        p.validate();
        return p;
    }
};
const Index& idx() { static Index table; return table; }
using Ranks=std::array<int,10000>;
Ranks load_key(const fs::path& dir) {
    auto path=dir/"std.secval";
    check(fs::exists(path),Error::missing);
    check(fs::file_size(path)==7051);
    std::array<unsigned char,7051> buf;
    std::ifstream in(path,std::ios::binary);
    check(bool(in.read(reinterpret_cast<char*>(buf.data()),buf.size())),Error::io);
    unsigned char hash[32];
    check(BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,buf.data(),ULONG(buf.size()),hash,32)==0,Error::io);
    std::string digest;
    for(int x:hash) for(int i:{x>>4,x&15}) digest+="0123456789abcdef"[i];
    check(digest=="5078bf84505fe2845a4af7c36907efa2d66b2eb76f149ce12faa248117405b68");
    std::istringstream lines(std::string(buf.begin(),buf.end()));
    std::string label;
    int lo,hi,n;
    check(bool(lines>>label>>lo>>label>>hi>>n) && lo==-299 && hi==299 && n==498);
    Ranks ranks;
    ranks.fill(absent);
    for(int i=0;i<n;++i) {
        Sector s;
        int r;
        check(bool(lines>>s.us>>s.them>>s.hand>>s.other_hand>>r));
        auto& target=ranks.at(sector_id(s));
        check(target==absent && -299<r && r<299);
        target=r;
    }
    return ranks;
}
struct File {
    int id=-1,slots=0;
    uint64_t used=0;
    std::ifstream in;
    std::map<int,int> overflow;
    void read(int64_t at,void* out,int n,Counters& stats) {
        in.seekg(at);
        check(bool(in.read(static_cast<char*>(out),n)),Error::io);
        ++stats.reads; stats.bytes+=n;
    }
    void open(const fs::path& root,int s,Counters& c) {
        id=-1;
        overflow.clear();
        if(in.is_open()) { in.close(); --c.handles; }
        std::string name="std";
        for(int m:{1000,100,10,1}) name+="_"+std::to_string(s/m%10);
        auto path=root/(name+".sec2");
        check(fs::exists(path),Error::missing);
        int64_t bytes=fs::file_size(path);
        slots=idx().size(s/1000,s/100%10);
        int64_t footer=64+3LL*slots;
        check(bytes>=footer+4);
        in.open(path,std::ios::binary);
        check(bool(in),Error::io);
        ++c.opens; ++c.handles;
        std::array<int,16> header{};
        read(0,header.data(),64,c);
        check(header[0]==2 && header[1]==3 && header[2]==12 && !(header[3]&255),Error::version);
        check(std::all_of(header.begin()+3,header.end(),[](int x){return x==0;}));
        int count;
        read(footer,&count,4,c);
        check(count>=0 && count<=slots && bytes==footer+4+8LL*count);
        check(count<=65536,Error::unsupported);
        for(int i=0;i<count;++i) {
            int pair[2];
            read(footer+4+8LL*i,pair,8,c);
            check(pair[0]>=0 && pair[0]<slots && (pair[1]<-2047 || pair[1]>2047)
                  && pair[1]>-1000000000 && pair[1]<1000000000 && overflow.emplace(pair[0],pair[1]).second);
            unsigned char w[3];
            read(64+3LL*pair[0],w,3,c);
            check(high(word(w))==-2048);
        }
        id=s;
    }
};
struct Page { int id=-1,start=-1; unsigned char data[stride]; };
}

struct Reader::Impl {
    fs::path dir;
    Ranks ranks;
    Counters c;
    std::array<File,16> files;
    uint64_t clock=0;
    std::vector<Page> pages;
    explicit Impl(const fs::path& d,int mib):dir(d),ranks(load_key(d)) {
        check(mib>=1 && mib<=128,Error::invalid);
        pages.resize((mib<<20)/sizeof(Page));
        c.pages=pages.size();
        idx();
    }
    File& file(int id) {
        File* victim=&files[0];
        for(auto& f:files) {
            if(f.id==id) { f.used=++clock; return f; }
            if(f.used<victim->used) victim=&f;
        }
        victim->open(dir,id,c);
        victim->used=++clock;
        return *victim;
    }
    int raw(File& f,int slot) {
        check(slot>=0 && slot<f.slots);
        int block=slot/N, start=block*N;
        Page& p=pages[(block+uint64_t(f.id)*104729)%pages.size()];
        if(p.id==f.id && p.start==start) ++c.hits;
        else {
            p.id=-1;
            f.read(64+3LL*start,p.data,3*std::min(N,f.slots-start),c);
            p.start=start; p.id=f.id;
        }
        return word(p.data+3*(slot-start));
    }
    Record read(const Position& p,int id) {
        Record v;
        v.sector=id;
        if(p.total(p.side)<3) {
            v.wdl=-1; v.dtm=0; v.absolute=-299;
            return v;
        }
        v.S=ranks[id];
        check(v.S!=absent,Error::unsupported);
        if(!p.them() && p.us()) {
            for(Mask empty=p.empty();empty;) {
                int i=pop_first(empty);
                check(!mills_at(p.us()|bit(i),i),Error::unsupported);
            }
        }
        File& f=file(id);
        auto a=idx().locate(p.us(),p.them());
        v.first=v.slot=a.slot;
        v.raw=v.resolved=raw(f,v.slot);
        for(int pass=0;;++pass) {
            v.r=low(v.resolved); v.d=high(v.resolved);
            if(v.d==-2048) {
                check(f.overflow.contains(v.slot));
                v.d=f.overflow.at(v.slot);
            }
            if(v.r || v.d>=0) break;
            check(!pass && v.d>=-16);
            Symmetry op(transforms[-1-v.d]);
            check(op.transform_mask(a.a)==a.a);
            const Mask target=op.transform_mask(a.b);
            check(target<a.b);
            for(int i=1;i<16;++i) {
                auto g=Symmetry(i);
                check(g.transform_mask(a.a)!=a.a || g.transform_mask(a.b)>=target);
            }
            v.slot=idx().direct(a.a,target).slot;
            check(v.slot!=v.first);
            v.resolved=raw(f,v.slot);
        }
        v.absolute=v.S+v.r;
        check(std::abs(v.absolute)<=299);
        if(std::abs(v.absolute)==299) {
            v.wdl=sign(v.absolute); v.dtm=v.d;
            check(v.d>=0 && (v.d&1)==(v.wdl==1));
        } else {
            v.wdl=0; v.rank=v.absolute;
        }
        check((status_valid(p)==Status::blocked_loss)==(v.dtm==0));
        return v;
    }
};

Reader::Reader(const fs::path& d,int mib):db(std::make_unique<Impl>(d,mib)) {}
Reader::~Reader()=default;
Counters Reader::stats() const { return db->c; }
int Reader::index(const Position& p) { p.validate(); return idx().locate(p.us(),p.them()).slot; }
Position Reader::inverse(int id,int slot) {
    check(id>=0 && id<10000 && db->ranks[id]!=absent,Error::unsupported);
    return idx().inverse(id,slot);
}
Record Reader::probe(const Position& p,Request req) {
    if(req!=Request::graph) return failed(req==Request::history?Error::history:Error::variant);
    if(!p.consistent()) return failed(Error::invalid);
    int s=sector_id(p.sector());
    try { return db->read(p,s); }
    catch(Error e) { return failed(e,s); }
    catch(const std::exception&) { return failed(Error::io,s); }
}
Record Reader::key(Key k,Request req) {
    try { return probe(Position::unpack(k),req); }
    catch(const std::invalid_argument&) { return failed(Error::invalid); }
}
void Reader::records(std::span<const Key> input,std::span<Record> output,Order order) {
    check(input.size()==output.size(),Error::invalid);
    std::vector<std::tuple<int,int,size_t>> todo;
    todo.reserve(input.size());
    for(size_t i=0;i<input.size();++i) {
        try {
            auto p=Position::unpack(input[i]);
            if(order==Order::input) output[i]=probe(p);
            else todo.emplace_back(sector_id(p.sector()),order==Order::block?index(p)/N:0,i);
        } catch(const std::invalid_argument&) { output[i]=failed(Error::invalid); }
    }
    std::sort(todo.begin(),todo.end());
    for(auto [s,b,i]:todo) output[i]=key(input[i]);
}
void Reader::batch(std::span<const Key> input,std::span<Result> output,Order order) {
    check(input.size()==output.size(),Error::invalid);
    std::vector<Record> full(input.size());
    records(input,full,order);
    for(size_t i=0;i<full.size();++i) output[i]=full[i].common();
}
Error Reader::rank(Key k,Record& root,std::vector<Choice>& out,Request req) {
    out.clear();
    root=key(k,req);
    if(root.error) return Error(root.error);
    auto p=Position::unpack(k);
    Moves list;
    generate_valid(p,list);
    if(!list.count) return root.dtm==0?Error::ok:Error::inconsistent;
    bool complete=true;
    for(auto m:list) {
        auto q=p;
        make(q,m);
        Choice a;
        a.move=m.code;
        if(status_valid(q)!=Status::ongoing) {
            a.child.wdl=-1; a.child.dtm=0; a.child.absolute=-299;
            a.child.sector=sector_id(q.sector());
            a.relative=299-root.S; a.second=1;
        } else {
            a.child=probe(q);
            if(a.child.error) { complete=false; out.push_back(a); continue; }
            a.relative=-a.child.absolute-root.S;
            a.second=1-sign(a.relative)*sign(a.child.r)*a.child.d;
        }
        a.wdl=-a.child.wdl;
        if(a.wdl) a.dtm=1+a.child.dtm;
        else a.rank=-a.child.absolute;
        out.push_back(a);
    }
    if(!complete) return Error::incomplete;
    auto ultra=[](const Choice& a){return std::pair(a.relative,-sign(a.relative)*a.second);};
    auto strong=[](const Choice& a){return std::pair(a.wdl,-a.wdl*a.dtm);};
    auto best=*std::max_element(out.begin(),out.end(),[&](auto& a,auto& b){return ultra(a)<ultra(b);});
    if(best.wdl!=root.wdl || best.dtm!=root.dtm || best.relative!=root.r ||
       (root.r && best.second!=root.d)) return Error::inconsistent;
    std::sort(out.begin(),out.end(),[&](auto& a,auto& b){
        return ultra(a)==ultra(b)?a.move<b.move:ultra(a)>ultra(b);
    });
    int u=0,t=0;
    for(size_t i=0;i<out.size();++i) {
        auto& a=out[i];
        if(i) { u+=ultra(a)!=ultra(out[i-1]); t+=strong(a)!=strong(out[i-1]); }
        a.ultra=u; a.strong=t; a.safe=a.wdl==root.wdl;
    }
    return Error::ok;
}
} // namespace malom

// Private serial C ABI v1. Keys and all results use caller-owned buffers.
using namespace malom;
#define API extern "C" __declspec(dllexport)
static_assert(sizeof(Record)==52 && sizeof(Choice)==88);
API int mal_open(const wchar_t* path,int mib,Reader** out) try {
    *out=new Reader(path,mib);
    return 0;
} catch(Error e) { return int(e); } catch(...) { return int(Error::io); }
API void mal_close(Reader* r) { delete r; }
API void mal_stats(Reader* r,Counters* c) { *c=r->stats(); }
API void mal_query(Reader* r,Key k,int req,Record* v) { *v=r->key(k,Request(req)); }
API int mal_batch(Reader* r,Key* k,int n,int order,Record* out) try {
    check(n>=0 && n<=1048576 && order>=0 && order<=2,Error::invalid);
    r->records({k,size_t(n)},{out,size_t(n)},Order(order));
    return 0;
} catch(Error e) { return int(e); } catch(...) { return int(Error::io); }
API int mal_rank(Reader* r,Key k,int req,Record* v,Choice* out,int* n) try {
    std::vector<Choice> a;
    auto e=r->rank(k,*v,a,Request(req));
    *n=int(a.size());
    std::copy(a.begin(),a.end(),out);
    return int(e);
} catch(...) { *n=0; return int(Error::io); }
API int mal_inverse(Reader* r,int s,int i,Key* key) try {
    *key=r->inverse(s,i).key();
    return 0;
} catch(Error e) { return int(e); } catch(...) { return int(Error::io); }
API int mal_index(Reader* r,Key k) try {
    return r->index(Position::unpack(k));
} catch(...) { return -1; }
