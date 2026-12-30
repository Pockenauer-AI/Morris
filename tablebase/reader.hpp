#pragma once
#include "index.hpp"
#include "teacher.hpp"
#include <filesystem>
#include <fstream>
#include <list>
#include <memory>
#include <numeric>
#include <unordered_map>
#include <zstd.h>

namespace mtb {
namespace fs=std::filesystem;
using teacher::Error;
using teacher::Result;
using teacher::Request;
using teacher::Order;
using teacher::failure;

constexpr U64 width=65536;
inline constexpr teacher::Descriptor identity{
    "egwy7/MTB1","a08e2ecd05590ffaf6c045efcac3c5b06b914e10","std-graph-v1","mover WDL, decisive plies",false};
struct Fault { Error code; };
inline void require(bool test,Error e=Error::corrupt) { if(!test) throw Fault{e}; }

// Decode integers explicitly. At no point does an unchecked disk count size a buffer.
template<class T> T integer(std::istream& f) {
    unsigned char b[sizeof(T)];
    require(bool(f.read(reinterpret_cast<char*>(b),sizeof b)));
    U64 x=0;
    for(unsigned i=0;i<sizeof b;++i) x |= U64(b[i])<<(8*i);
    return static_cast<T>(x);
}
struct Table {
    U64 slots,blocks,payload;
    std::vector<U64> offsets,esc;
    std::vector<std::uint16_t> extended;

    Table(std::ifstream& f,U64 count) {
        f.seekg(0,std::ios::end);
        auto length=f.tellg();
        require(length>=48);
        f.seekg(0);
        char magic[4];
        require(bool(f.read(magic,4)));
        require(std::string_view(magic,3)=="MTB");
        require(magic[3]=='1',Error::version);
        require(integer<std::uint32_t>(f)==width,Error::version);
        slots=integer<U64>(f);
        blocks=integer<U64>(f);
        U64 n=integer<U64>(f);
        require(slots==count && slots>0 && blocks==(count+width-1)/width && n<=slots);
        // Current upstream has no overflows. Guard extended tables independently.
        require(n<=65536,Error::unsupported);
        payload=32+8*(blocks+1)+10*n;
        require(payload<U64(length));
        offsets.resize(blocks+1);
        for(auto& off:offsets) off=integer<U64>(f);
        require(!offsets.front() && offsets.back()==U64(length)-payload);
        for(U64 i=0;i<blocks;++i)
            require(offsets[i]<offsets[i+1] && offsets[i+1]-offsets[i]<=ZSTD_compressBound(width));
        esc.resize(n);
        extended.resize(n);
        for(U64 i=0;i<n;++i) {
            esc[i]=integer<U64>(f);
            require(esc[i]<slots && (i==0 || esc[i]>esc[i-1]));
        }
        for(auto& v:extended) {
            v=integer<std::uint16_t>(f);
            require(v>=255);
        }
    }

    void load(std::ifstream& f,U64 block,std::vector<unsigned char>& input,
              std::vector<unsigned char>& output) const {
        require(block<blocks);
        U64 n=std::min(width,slots-block*width);
        input.resize(offsets[block+1]-offsets[block]);
        f.clear();
        f.seekg(static_cast<std::streamoff>(payload+offsets[block]));
        require(bool(f),Error::io);
        require(bool(f.read(reinterpret_cast<char*>(input.data()),input.size())));
        require(ZSTD_findFrameCompressedSize(input.data(),input.size())==input.size());
        require(ZSTD_getFrameContentSize(input.data(),input.size())==n);
        output.resize(n);
        auto got=ZSTD_decompress(output.data(),n,input.data(),input.size());
        require(!ZSTD_isError(got) && got==n);
        auto it=std::lower_bound(esc.begin(),esc.end(),block*width);
        for(auto b=std::find(output.begin(),output.end(),255);b!=output.end();
            b=std::find(b+1,output.end(),255)) {
            require(it!=esc.end() && *it==block*width+(b-output.begin()));
            ++it;
        }
        require(it==esc.end() || *it>=block*width+n);
    }
    int value(U64 i,unsigned char v) const {
        if(v!=255) return v;
        auto it=std::lower_bound(esc.begin(),esc.end(),i);
        require(it!=esc.end() && *it==i);
        return extended[it-esc.begin()];
    }
};

inline Result decode(int v,int id,U64 slot) {
    Result r;
    r.raw=v;
    r.sector=id;
    r.slot=slot;
    r.dtm=v-1;
    r.wdl=std::int8_t(!v ? 0 : (v&1) ? -1 : 1);
    return r;
}
struct Statistics { U64 hits=0,misses=0,opens=0,bytes=0; };
struct Page { U64 id; std::vector<unsigned char> data; };

class Reader final:public teacher::Source {
    fs::path directory;
    std::size_t capacity;
    using Pages=std::list<Page>;
    Pages lru;
    std::unordered_map<U64,Pages::iterator> cache;
    struct Open { int id; std::ifstream stream; Table table; };
    std::list<Open> handles; // both header and handle storage bounded by count
    std::vector<unsigned char> compressed;

    Open& file(Sector s) {
        const int id=s.id();
        for(auto it=handles.begin();it!=handles.end();++it) if(it->id==id) {
            handles.splice(handles.begin(),handles,it);
            return handles.front();
        }
        fs::path path=directory/s.file();
        require(fs::exists(path),Error::missing);
        require(fs::is_regular_file(path),Error::io);
        if(handles.size()>=16) handles.pop_back();
        std::ifstream f(path,std::ios::binary);
        require(bool(f),Error::io);
        Table meta(f,index.size(s));
        handles.push_front(Open{id,std::move(f),std::move(meta)});
        ++stats.opens;
        return handles.front();
    }
    // A cached byte 255 is interpreted using the validated file's escape list.
    Result read(Sector s,U64 i) {
        const U64 block=i/width, page=(U64(s.id())<<32)|block;
        auto hit=cache.find(page);
        if(hit==cache.end()) {
            ++stats.misses;
            auto& opened=file(s);
            require(i<opened.table.slots,Error::invalid);
            Page p{page,{}};
            if(lru.size()>=capacity) {
                auto& last=lru.back();
                cache.erase(last.id);
                p.data.swap(last.data);
                lru.pop_back();
            }
            p.data.reserve(width);
            opened.table.load(opened.stream,block,compressed,p.data);
            stats.bytes+=p.data.size();
            lru.push_front(std::move(p));
            cache.emplace(page,lru.begin());
        } else {
            ++stats.hits;
            lru.splice(lru.begin(),lru,hit->second);
        }
        const auto& buf=lru.front().data;
        require(i%width<buf.size(),Error::invalid);
        auto v=buf[i%width];
        return decode(v==255 ? file(s).table.value(i,v) : v,s.id(),i);
    }
    Result locate(const Position& p) {
        if(!p.consistent()) return failure(Error::invalid);
        auto s=sector(p);
        if(p.total(p.side)<3) {
            auto r=teacher::terminal();
            r.sector=s.id();
            return r;
        }
        if(!s.supported()) return failure(Error::unsupported,s.id());
        Result r;
        r.sector=s.id();
        r.slot=index.slot_valid(p);
        return r;
    }
    Result resolve(Result r) {
        if(r.slot==teacher::no_slot) return r;
        try { return read(Sector::of(r.sector),r.slot); }
        catch(Fault f) { r.error=f.code; }
        catch(...) { r.error=Error::io; }
        return r;
    }
public:
    Index index;
    Statistics stats;
    explicit Reader(fs::path dir,unsigned mib=32):directory(std::move(dir)),capacity(mib*16u) {
        if(mib<1 || mib>256) throw std::invalid_argument("cache must be 1..256 MiB");
    }
    Reader(const Reader&)=delete;
    teacher::Descriptor descriptor() const override { return identity; }
    std::size_t pages() const { return lru.size(); }
    std::size_t open_files() const { return handles.size(); }
    void reset() { cache.clear(); lru.clear(); handles.clear(); stats={}; }
    Result query(const Position& p,Request mode=Request::graph) override {
        if(mode!=Request::graph) return failure(mode==Request::history ? Error::history : Error::variant);
        try { return resolve(locate(p)); }
        catch(...) { return failure(Error::io); }
    }
    Result raw(Sector s,U64 slot) {
        try {
            if(!s.supported()) return failure(Error::unsupported);
            if(slot>=index.size(s)) return failure(Error::invalid,s.id());
            return read(s,slot);
        } catch(Fault f) { return failure(f.code,s.id()); }
        catch(...) { return failure(Error::io,s.id()); }
    }
    void batch(std::span<const Key> input,std::span<Result> out,Order order=Order::block) override {
        if(out.size()!=input.size()) throw std::invalid_argument("batch buffer mismatch");
        std::vector<std::size_t> perm;
        perm.reserve(input.size());
        for(std::size_t i=0;i<input.size();++i) {
            try { out[i]=locate(Position::unpack(input[i])); }
            catch(const std::invalid_argument&) { out[i]=failure(Error::invalid); }
            catch(...) { out[i]=failure(Error::io); }
            if(out[i].slot!=teacher::no_slot) perm.push_back(i);
        }
        if(order!=Order::input) std::stable_sort(perm.begin(),perm.end(),[&](auto a,auto b) {
            if(out[a].sector!=out[b].sector) return out[a].sector<out[b].sector;
            return order==Order::block && out[a].slot/width<out[b].slot/width;
        });
        for(auto i:perm) out[i]=resolve(out[i]);
    }
    template<class F> U64 scan(Sector s,F accept) {
        require(s.supported(),Error::unsupported);
        auto& f=file(s);
        std::vector<unsigned char> buf;
        for(U64 b=0;b<f.table.blocks;++b) {
            f.table.load(f.stream,b,compressed,buf);
            accept(f.table,b*width,buf);
        }
        return f.table.slots;
    }
};
} // namespace mtb
