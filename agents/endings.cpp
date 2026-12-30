// Teacher-free closed endgame family. No M1 rules, geometry, hashing or symmetry tables.
// Reverse propagation on weighted orbits, with lower sectors settled in increasing material.
#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using U=std::uint32_t;
using Octet=std::uint8_t;
using Small=std::uint16_t;
using Value=std::int8_t;
using Count=std::uint64_t;
using Clock=std::chrono::steady_clock;
using Path=std::filesystem::path;
constexpr U full=(1u<<24)-1;
// Every pair of orientations is solved together, only after all of its
// possible capture children. Slot numbers use 27 bits even in 5 against 5.
constexpr int groups[9][2]={{3,3},{3,4},{4,3},{4,4},{3,5},{5,3},{4,5},{5,4},{5,5}};
constexpr int endOfLevel[7]={0,1,3,4,6,8,9};

void check(bool valid,const char* why) {
    if(!valid) throw std::runtime_error(why);
}
int pull(U& x) {
    const int i=std::countr_zero(x);
    x&=x-1;
    return i;
}
U bit(int i) {return 1u<<i;}
int kind(int a,int b) {
    constexpr int byPair[3][3]={{0,1,4},{2,3,6},{5,7,8}};
    return byPair[a-3][b-3];
}
int orient(int v) {return !v?0:(v>0?-1-v:1-v);}
int quality(int v) {return v>0?512-v:v<0?-512-v:0;}

struct Diagram {
    U near[24]{},pair[24][2]{};
    void line(int a,int b,int c) {
        near[a]|=bit(b); near[c]|=bit(b); near[b]|=bit(a)|bit(c);
        U line_bits=bit(a)|bit(b)|bit(c);
        for(int p:{a,b,c}) pair[p][pair[p][0]!=0]=line_bits^bit(p);
    }
    Diagram() {
        for(int m=0;m<8;m+=2) {
            for(int r:{0,8,16})line(r+(m+7)%8,r+m,r+m+1);
            line(m,m+8,m+16);
        }
        for(const auto& p:pair)check(p[0]&&p[1],"missing line");
    }
    bool closed(U men,int x) const {
        return (pair[x][0]&men)==pair[x][0]||(pair[x][1]&men)==pair[x][1];
    }
    U loose(U men) const {
        U eligible=0;
        for(U left=men;left;) {
            const int i=pull(left);
            if(!closed(men,i))eligible|=bit(i);
        }
        return eligible?eligible:men;
    }
    template<class F> void moves(U a,U b,bool fly,F f) const {
        U allowed=0;
        for(U stones=a;stones;) {
            const int x=pull(stones);
            const U empty=full^(a|b);
            for(U ends=fly?empty:empty&near[x];ends;) {
                const int y=pull(ends);
                U placed=(a^bit(x))|bit(y);
                if(!closed(placed,y))f(b,placed,false);
                else {
                    if(!allowed)allowed=loose(b);
                    for(U takes=allowed;takes;)f(b^bit(pull(takes)),placed,true);
                }
            }
        }
    }
} board;

struct Pieces {
    int stones=0;
    U choose[25][6]{};
    std::vector<U> set,reps,first,ops;
    std::vector<std::array<Small,16>> image;
    U rank(U men) const {
        U id=0;
        for(int n=stones;n;--n) {
            const int p=31-std::countl_zero(men);
            men^=bit(p);
            id+=choose[p][n];
        }
        return id;
    }
    explicit Pieces(int count):stones(count) {
        for(int i=0;i<25;++i) {
            choose[i][0]=1;
            for(int k=1;k<=std::min(i,5);++k)choose[i][k]=choose[i-1][k-1]+choose[i-1][k];
        }
        for(U x=bit(count)-1;x<=full;) {
            check(rank(x)==set.size(),"colex");
            set.push_back(x);
            const U low=x&(~x+1U),next=x+low;
            x=next|(((x^next)>>2)/low);
        }
        check(set.size()==choose[24][count]&&set.size()<65536,"piece count");
        image.resize(set.size());first.resize(set.size());ops.resize(set.size());
        for(U i=0;i<set.size();++i) {
            U best=U(set.size());
            for(int s=0;s<16;++s) {
                U mask=0;
                for(U t=set[i];t;) {
                    int old=pull(t);
                    int ring=s&8?2-old/8:old/8;
                    int corner=((s&4?-old:old)+2*(s&3))&7;
                    mask|=bit(8*ring+corner);
                }
                U v=rank(mask);
                image[i][s]=Small(v);
                if(v<best) {best=v;ops[i]=0;}
                if(v==best)ops[i]|=bit(s);
            }
            if(best==i) {first[i]=U(reps.size());reps.push_back(i);}
            else first[i]=first[best];
        }
    }
};

struct Cell {
    Small needed=0;
    Octet orbit=0,delay=0,promise=255;
};
struct Sector {
    const Pieces *a=nullptr,*b=nullptr;
    U span=0;
    std::vector<Value> value;
    std::vector<Cell> work;
    int type=0;
    Count edges=0,raw=0,classes=0,captures=0;
    void init(int id,const Pieces& left,const Pieces& right) {
        type=id;a=&left;b=&right;span=U(right.set.size());
        const auto size=span*left.reps.size();
        check(size<(1u<<27),"slot width");
        value.resize(size);work.resize(size);
    }
    U index(U us,U them) const {
        U i=a->rank(us),j=b->rank(them);
        U maps=a->ops[i];
        U low=b->image[j][pull(maps)];
        while(maps)low=std::min<U>(low,b->image[j][pull(maps)]);
        return a->first[i]*span+low;
    }
    template<class F> void each(F f) const {
        for(U r=0;r<a->reps.size();++r) {
            const U x=a->reps[r],us=a->set[x];
            for(U j=0;j<span;++j) {
                const U them=b->set[j];
                if(us&them)continue;
                int stabilizer=0;
                for(U ops=a->ops[x];ops;) {
                    U k=b->image[j][pull(ops)];
                    if(k<j) {stabilizer=0;break;}
                    stabilizer+=(k==j);
                }
                if(stabilizer)f(r*span+j,us,them,16/stabilizer);
            }
        }
    }
    std::string name() const {return std::to_string(10*a->stones+b->stones);}
};

struct Solver {
    Pieces three{3},four{4},five{5};
    Sector sectors[9];
    // Bucket d records a proposed win or forced loss in d completed turns.
    std::array<std::vector<U>,127> bucket;
    const Pieces& deck(int n) {return n==3?three:n==4?four:five;}
    void event(Sector& s,U id,bool win,int d) {
        check(d>=0&&d<int(bucket.size()),"distance overflow");
        if(win) {
            auto& current=s.work[id].promise;
            if(d>=current)return;
            current=Octet(d);
        }
        bucket[d].push_back(id|(U(s.type)<<27)|(U(win)<<31));
    }
    int child(const Sector& s,U us,U them,bool capture) const {
        int n=s.b->stones-int(capture);
        if(n==2)return -1;
        const auto& next=sectors[kind(n,s.a->stones)];
        return next.value[next.index(us,them)];
    }
    void seeds(int type) {
        auto& s=sectors[type];
        s.init(type,deck(groups[type][0]),deck(groups[type][1]));
        s.each([&](U id,U a,U b,int orbit) {
            Cell& w=s.work[id];
            w.orbit=Octet(orbit);
            int unresolved=0,delay=0,earliest=255;
            board.moves(a,b,s.a->stones==3,[&](U us,U them,bool take) {
                ++s.edges;
                if(!take){++unresolved;return;}
                ++s.captures;
                const int v=child(s,us,them,true);
                if(v>0)delay=std::max(delay,v);
                else {
                    ++unresolved;
                    if(v<0)earliest=std::min(earliest,-v);
                }
            });
            check(unresolved*orbit<65536,"out-degree");
            w.needed=Small(unresolved*orbit);
            w.delay=Octet(delay);
            if(earliest<255)event(s,id,true,earliest);
            if(!unresolved)event(s,id,false,delay);
            s.raw+=orbit;++s.classes;
        });
        check(s.raw==s.a->set.size()*s.b->choose[24-s.a->stones][s.b->stones],"coverage");
    }
    void propagate() {
        for(int d=0;d<int(bucket.size());++d) {
            for(U item:bucket[d]) {
                const U id=item&((1u<<27)-1);
                const bool win=(item>>31)!=0;
                Sector& s=sectors[item>>27&15];
                if(s.value[id])continue; // a faster winning continuation was found
                s.value[id]=Value(win?d+1:-d-1);
                const int mass=s.work[id].orbit;
                const U us=s.a->set[s.a->reps[id/s.span]],them=s.b->set[id%s.span];
                auto& backwards=sectors[kind(s.b->stones,s.a->stones)];
                for(U t=them;t;) {
                    int y=pull(t);
                    if(board.closed(them,y))continue;
                    U origins=full^(us|them);
                    if(s.b->stones!=3)origins&=board.near[y];
                    while(origins) {
                        U before=(them^bit(y))|bit(pull(origins));
                        U parent=backwards.index(before,us);
                        if(backwards.value[parent])continue;
                        Cell& w=backwards.work[parent];
                        if(!win)event(backwards,parent,true,d+1);
                        else {
                            check(w.needed>=mass,"reverse credit underflow");
                            w.needed=Small(w.needed-mass);
                            if(!w.needed)event(backwards,parent,false,std::max<int>(d+1,w.delay));
                        }
                    }
                }
            }
            bucket[d].clear();
        }
    }

    void emit(int type,const Path& dir) {
        auto& s=sectors[type];
        std::ofstream ranks(dir/(s.name()+".rank"),std::ios::binary);
        std::ofstream picks(dir/(s.name()+".pick"),std::ios::binary);
        std::ofstream reduced(dir/(s.name()+".reduced"),std::ios::binary);
        std::ofstream outcomes(dir/(s.name()+".outcome"),std::ios::binary);
        Count w=0,l=0,t=0,stuck=0;
        int longest=0,longLoss=0,width=0;
        s.each([&](U id,U a,U b,int) {
            const int v=s.value[id];
            int best=-1,choice=255,n=0;
            board.moves(a,b,s.a->stones==3,[&](U us,U them,bool take) {
                int q=orient(child(s,us,them,take));
                if(quality(q)>quality(best)){best=q;choice=n;}
                ++n;
            });
            check(v==best&&n<=255,"inconsistent forward distance");
            check(!v||(v>0?v%2==0:v%2==-1),"turn parity");
            if(v>0){++w;longest=std::max(longest,v-1);}
            else if(v<0){++l;longLoss=std::max(longLoss,-v-1);}
            else ++t;
            width=std::max(width,n);
            stuck+=!n;
            ranks.put(char(v&255));
            picks.put(char(choice));
            reduced.put(char(v>0?0:!v?1:2+(-v-1)/2));
            outcomes.put(char(v>0?2:!v?1:0));
        });
        ranks.close();picks.close();reduced.close();outcomes.close();
        check(ranks&&picks&&reduced&&outcomes,"output failure");
        std::cout<<"{\"sector\":\""<<s.name()<<"\",\"classes\":"<<s.classes
          <<",\"physical\":"<<s.raw<<",\"turns\":"<<s.edges<<",\"takes\":"<<s.captures
          <<",\"blocked\":"<<stuck<<",\"win\":"<<w<<",\"draw\":"<<t<<",\"loss\":"<<l
          <<",\"longWin\":"<<longest<<",\"longLoss\":"<<longLoss<<",\"maxLegal\":"<<width<<"}\n";
        std::vector<Cell>().swap(s.work);
    }
    void solve(const Path& dir,int stop) {
        const auto start=Clock::now();
        for(int range=1;range<=stop;range++) {
            int from=endOfLevel[range-1],to=endOfLevel[range]-1;
            for(int i=from;i<=to;++i)
                check(kind(groups[i][0],groups[i][1])==i,"dependency order");
            for(int i=from;i<=to;++i)seeds(i);
            propagate();
            for(int i=from;i<=to;++i)emit(i,dir);
        }
        std::cout<<"{\"seconds\":"<<std::chrono::duration<double>(Clock::now()-start).count()<<"}\n";
    }
};
}

int main(int argc,char** argv) try {
    if(argc!=3)throw std::invalid_argument("endings <existing scratch directory> <level 1..6>");
    const int limit=std::stoi(argv[2]);
    check(limit>=1&&limit<=6&&std::filesystem::is_directory(argv[1]),"bad arguments");
    Solver solver;
    solver.solve(argv[1],limit);
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"endings: "<<e.what()<<'\n';
    return 1;
}
