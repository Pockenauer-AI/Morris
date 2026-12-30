// Private harness for the pinned upstream reader. No Morris headers.
// Trusted inputs only. Queries are grouped by sector to keep one hash resident.
#include "stdafx.h"
#include "common.h"
#include "hash.h"
#include "symmetries.h"
#include "gui.h"
int first_slot;
void failwith(string s) { throw runtime_error(s); }
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    init_sec_vals();
    init_sym_lookuptables();
    Sector* current=nullptr;
    auto clear=[&] {
        if(current) { current->release_hash(); delete current; current=nullptr; }
    };
    char op;
    while(cin>>op) {
        if(op=='G') {
            for(int i=0;i<16;++i)
                for(int p=0;p<24;++p) cout<<sym24(i,1<<p)<<' ';
            cout<<'\n';
        } else if(op=='Q') {
            long long k;
            cin>>k;
            board a=k&mask24, b=(k>>24)&mask24;
            int h=k>>48&15, j=k>>52&15;
            if(k>>56) { swap(a,b); swap(h,j); }
            id x(__popcnt(int(a)),__popcnt(int(b)),h,j);
            if(!current || current->id!=x) {
                clear();
                if(!sec_vals.count(x) || !ifstream(x.file_name()).good()) return 2;
                current=new Sector(x);
                current->allocate_hash();
            }
            auto r=current->hash->hash(a|(b<<24));
            auto raw=current->extract(first_slot);
            auto stored=current->extract(r.first);
            gui_eval_elem2 g(r.second,current);
            cout<<x.W<<x.B<<x.WF<<x.BF<<' '<<current->sval<<' '<<first_slot<<' '
                <<raw.first<<' '<<raw.second<<' '<<r.first<<' '<<stored.first<<' '
                <<stored.second<<' '<<g.key1<<' '<<g.key2<<' '<<g.akey1()<<'\n';
        } else if(op=='R') {
            // Ordered action tuples from the independent query pass.
            int S,n;
            cin>>S>>n;
            Sector parent(sec_vals.begin()->first), child(sec_vals.begin()->first);
            parent.sval=short(S);
            vector<gui_eval_elem2> v;
            for(int i=0;i<n;++i) {
                int C,r,d;
                cin>>C>>r>>d;
                child.sval=short(C);
                auto z=C==-300 ? gui_eval_elem2::virt_loss_val() : gui_eval_elem2(short(r),d,&child);
                v.push_back(z.undo_negate(&parent));
            }
            for(bool strong:{false,true}) {
                gui_eval_elem2::ignore_DD=strong;
                vector<int> idx(n), groups(n);
                for(int i=0;i<n;++i) idx[i]=i;
                sort(idx.begin(),idx.end(),[&](int a,int b){return v[a].CompareTo(v[b])>0;});
                int g=0;
                for(int i=0;i<n;++i) {
                    if(i && v[idx[i-1]].CompareTo(v[idx[i]])) ++g;
                    groups[idx[i]]=g;
                }
                for(int x:groups) cout<<x<<' ';
            }
            for(auto& e:v) cout<<e.key1<<' '<<e.key2<<' ';
            cout<<'\n';
            sector_objs.resize(current?1:0);
        } else return 3;
    }
    clear();
}
