#include "reader.hpp"
#include <cstddef>
#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif
using mtb::Reader;
using mtb::U64;
using teacher::Result;
using teacher::Error;
using morris::Position;

struct Turn {
    Result child;
    int word,wdl,dtm,best,progress;
};
static_assert(sizeof(Result)==32 && sizeof(Turn)==56);
EXPORT const char* mtb_revision_v1() { return mtb::identity.revision.data(); }
EXPORT Reader* mtb_open_v1(const char* root,unsigned mib) try {
    if(!root) return nullptr;
    return new Reader(std::filesystem::path(std::u8string(reinterpret_cast<const char8_t*>(root))),mib);
} catch(...) { return nullptr; }
EXPORT void mtb_close_v1(Reader* r) { delete r; }
EXPORT int mtb_batch_v1(Reader* r,const U64* keys,Result* results,std::size_t n,int order) try {
    if(!r || !keys || !results || order<0 || order>2 || n>1048576) return -1;
    r->batch({keys,n},{results,n},teacher::Order(order));
    return 0;
} catch(...) { return -1; }
EXPORT int mtb_query_v1(Reader* r,U64 key,int mode,Result* out) try {
    if(!r || !out || mode<0 || mode>2) return -1;
    *out=r->query(Position::unpack(key),teacher::Request(mode));
    return 0;
} catch(const std::invalid_argument&) { *out=teacher::failure(Error::invalid); return 0; }
catch(...) { return -1; }
EXPORT int mtb_turns_v1(Reader* r,U64 key,Result* root,Turn* turns,int capacity,int* status) try {
    if(!r || !root || !turns || !status || capacity<0) return -1;
    auto e=teacher::evaluate(*r,Position::unpack(key));
    if(e.actions.size()>std::size_t(capacity)) return -1;
    *root=e.root;
    *status=int(e.error);
    int i=0;
    for(const auto& a:e.actions) turns[i++]={a.child,a.move.code,a.wdl,a.dtm,a.best,a.progress};
    return i;
} catch(const std::invalid_argument&) {
    *root=teacher::failure(Error::invalid); *status=int(Error::invalid); return 0;
} catch(...) { return -1; }
EXPORT int mtb_raw_v1(Reader* r,int id,U64 slot,Result* out,U64* key,U64* canonical) try {
    if(!r || !out || !key || !canonical) return -1;
    auto s=mtb::Sector::of(id);
    *out=r->raw(s,slot);
    if(*out) {
        auto p=r->index.inverse(s,slot);
        *key=p.key();
        *canonical=r->index.slot_valid(p);
    }
    return 0;
} catch(...) { return -1; }
EXPORT int mtb_stats_v1(Reader* r,U64* values,int reset) {
    if(!r || !values) return -1;
    values[0]=r->stats.hits;
    values[1]=r->stats.misses;
    values[2]=r->stats.opens;
    values[3]=r->stats.bytes;
    values[4]=r->pages();
    values[5]=r->open_files();
    if(reset) r->reset();
    return 0;
}
