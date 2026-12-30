// Release-specific structural pass. The verified archive has empty footers.
// Check every redirect against the actual stabilizer minimum and count the
// remaining records by absolute draw class, WDL and decisive distance.
#include "tablebase/malom.hpp"
#include <iostream>
#include <fstream>
#include <map>
#include <chrono>
#include <numeric>
using namespace morris;
using namespace std::chrono;
using Counts=std::map<int,Key>;
void expect(bool v) { if(!v) throw std::runtime_error("format invariant"); }
int main(int argc,char** argv) try {
    if(argc!=2) return 2;
    std::filesystem::path dir=argv[1];
    malom::Reader db(dir,1);
    std::ifstream keys(dir/"std.secval");
    std::string line;
    for(int i=0;i<3;++i) std::getline(keys,line);
    int a,b,h,j,S;
    while(keys>>a>>b>>h>>j>>S) {
        auto start=steady_clock::now();
        int id=1000*a+100*b+10*h+j;
        std::string digits=std::to_string(id+10000);
        std::string name="std";
        for(int i=1;i<=4;++i) name+="_"+digits.substr(i,1);
        auto path=dir/(name+".sec2");
        std::ifstream f(path,std::ios::binary);
        int size=int((std::filesystem::file_size(path)-68)/3);
        auto p=db.inverse(id,size-1);
        auto v=db.probe(p);
        expect(!v.error && v.S==S && v.first==size-1);
        int tail;
        f.seekg(64+3LL*size);
        f.read(reinterpret_cast<char*>(&tail),4);
        expect(f.good() && tail==0);
        f.seekg(64);
        std::vector<unsigned char> data(3*262144);
        Counts draws;
        int hist[599]{};
        int redirects=0,win=0,loss=0,longest=0,counts=0,negative=0;
        for(int offset=0;offset<size;offset+=262144) {
            int n=std::min(size-offset,262144);
            f.read(reinterpret_cast<char*>(data.data()),n*3);
            expect(f.good());
            for(int i=0;i<n;++i) {
                auto r=data.data()+3*i;
                int x=((r[0]+256*(r[1]&15))^2048)-2048;
                int d=(((r[1]>>4)+16*r[2])^2048)-2048;
                if(!x && d<0) {
                    expect(d>=-16);
                    auto position=db.inverse(id,offset+i);
                    auto op=Symmetry(malom::transforms[-1-d]);
                    expect(op.transform_mask(position.us())==position.us());
                    auto dst=op.transform_mask(position.them());
                    expect(dst<position.them() && dst==canonical_relative(position).them);
                    ++redirects;
                } else {
                    int z=S+x;
                    expect(d!=-2048 && z>=-299 && z<=299);
                    if(z==299 || z==-299) {
                        expect(d>=0 && (d%2)==(z==299));
                        longest=std::max(longest,d);
                        if(z>0) ++win;
                        else ++loss;
                    } else {
                        ++hist[z+299]; counts+=!x; negative+=d<0;
                    }
                }
            }
        }
        std::cout<<"{\"id\":"<<id<<",\"physical\":"<<size<<",\"redirects\":"<<redirects
                 <<",\"wins\":"<<win<<",\"losses\":"<<loss<<",\"max_dtm\":"<<longest
                 <<",\"counts\":"<<counts<<",\"negative_d\":"<<negative<<",\"draws\":{";
        bool comma=false;
        for(int z=-298;z<=298;++z) if(hist[z+299]) {
            std::cout<<(comma?",":"")<<"\""<<z<<"\":"<<hist[z+299];
            comma=true;
        }
        std::cout<<"},\"seconds\":"<<duration<double>(steady_clock::now()-start).count()<<"}\n"<<std::flush;
    }
} catch(teacher::Error e){std::cerr<<teacher::messages[int(e)]; return 1;}
catch(const std::exception& e){std::cerr<<e.what();return 1;}
