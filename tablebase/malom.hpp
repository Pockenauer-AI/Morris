#pragma once
#include "teacher.hpp"
#include "engine/symmetry.hpp"
#include <filesystem>
#include <memory>

namespace malom {
using namespace teacher;
namespace fs=std::filesystem;
constexpr int absent=INT32_MIN;
constexpr std::string_view revision="fcfd8fb86b4e8d18fe700676049f7662b0258cfd";
constexpr int transforms[]={1,2,3,6,4,5,7,8,9,10,11,14,12,13,15,0};
constexpr int sector_id(Sector s) {
    return 1000*s.us+100*s.them+10*s.hand+s.other_hand;
}
struct Record {
    int error=int(Error::ok), sector=-1, S=absent;
    int first=-1, raw=-1, slot=-1, resolved=-1;
    int r=absent, d=absent, absolute=absent, wdl=-2, dtm=-1, rank=absent;
    Result common() const {
        return {slot<0?no_slot:uint64_t(slot),sector,dtm,raw,rank,int8_t(wdl),Error(error)};
    }
};
struct Choice {
    Record child;
    int move=-1, wdl=-2, dtm=-1, rank=absent;
    int relative=absent, second=absent;
    int strong=-1, ultra=-1, safe=-1;
};
struct Counters { uint64_t opens=0, reads=0, bytes=0, hits=0, handles=0, pages=0; };
class Reader final:public Source {
    struct Impl;
    std::unique_ptr<Impl> db;
public:
    explicit Reader(const fs::path& directory,int mib=8);
    ~Reader();
    Descriptor descriptor() const override {
        return {"Malom/Standard-DD-89adjusted",revision,"std-graph-v1","completed plies",true};
    }
    Record probe(const Position&,Request=Request::graph);
    Record key(Key,Request=Request::graph);
    Result query(const Position& p,Request req=Request::graph) override { return probe(p,req).common(); }
    void batch(std::span<const Key>,std::span<Result>,Order=Order::block) override;
    void records(std::span<const Key>,std::span<Record>,Order=Order::block);
    Error rank(Key,Record&,std::vector<Choice>&,Request=Request::graph);
    int index(const Position&);
    Position inverse(int sector,int slot);
    Counters stats() const;
};
} // namespace malom
