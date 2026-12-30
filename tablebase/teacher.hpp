#pragma once
#include "engine/rules.hpp"
#include <vector>
#include <span>
#include <string_view>
#include <limits>
#include <optional>

namespace teacher {
using namespace morris;
enum class Error : std::int8_t {
    ok, missing, variant, unsupported, invalid, history, corrupt, version, io, incomplete, inconsistent
};
inline constexpr const char* messages[]{"ok","missing","variant","unsupported","invalid","history",
                                        "corrupt","version","io","incomplete","inconsistent"};
inline constexpr std::uint64_t no_slot = ~std::uint64_t{0};
struct Descriptor {
    std::string_view id,revision,rules,units;
    bool strategic_draws;
};
struct Result {
    std::uint64_t slot=no_slot;
    std::int32_t sector=-1;
    std::int32_t dtm=-1; // absent for a draw or error
    std::int32_t raw=-1;
    std::int32_t rank=std::numeric_limits<std::int32_t>::min(); // unavailable
    std::int8_t wdl=-2; // unavailable
    Error error=Error::ok;
    explicit operator bool() const { return error==Error::ok && wdl>=-1; }
};
inline Result failure(Error e,int s=-1) { Result r; r.error=e; r.sector=s; return r; }
inline Result terminal() { Result r; r.wdl=-1; r.dtm=0; return r; }
enum class Request { graph, history, variant };
enum class Order { input, sector, block };
struct Source {
    virtual ~Source()=default;
    virtual Descriptor descriptor() const=0;
    virtual Result query(const Position&,Request=Request::graph)=0;
    virtual void batch(std::span<const Key>,std::span<Result>,Order=Order::block)=0;
};
struct Action {
    Move move;
    Result child;
    int wdl=-2, dtm=-1; // parent perspective
    bool best=false, progress=false;
};
struct Evaluation {
    Result root;
    std::vector<Action> actions;
    Error error=Error::ok;
    int best=-2, distance=-1;
};
inline Evaluation evaluate(Source& db,const Position& p) {
    Evaluation e;
    e.root=db.query(p);
    if(!e.root) { e.error=e.root.error; return e; }
    Moves list;
    generate_valid(p,list);
    if(!list.count) {
        if(e.root.wdl!=-1 || e.root.dtm!=0) e.error=Error::inconsistent;
        return e;
    }
    e.actions.reserve(list.count);
    bool complete=true;
    for(Move m:list) {
        Position child=p;
        make(child,m);
        const auto v=status_valid(child)==Status::ongoing ? db.query(child) : terminal();
        Action a{m,v};
        if(!v) complete=false;
        else {
            a.wdl=-v.wdl;
            a.dtm=v.dtm<0 ? -1 : v.dtm+1;
            if(a.wdl>e.best || (a.wdl==e.best && a.wdl*(a.dtm-e.distance)<0)) {
                e.best=a.wdl;
                e.distance=a.dtm;
            }
        }
        e.actions.push_back(a);
    }
    if(!complete || e.best!=e.root.wdl || e.distance!=e.root.dtm) {
        e.error=complete ? Error::inconsistent : Error::incomplete;
        e.best=-2; e.distance=-1;
        return e;
    }
    for(auto& a:e.actions) {
        a.best=a.wdl==e.best;
        a.progress=a.best && a.dtm==e.distance; // all draws stay tied
    }
    return e;
}
} // namespace teacher
