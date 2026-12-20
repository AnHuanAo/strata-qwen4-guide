// CPU-only synthetic replay, including the observed SM120 overshoot and the original LRU policy.
#include "checkpoint_policy.hpp"
#include "strata/program/conv_cache.hpp"
#include <algorithm>
#include <cstdio>
#include <stdexcept>
#include <string_view>
using namespace strata::program;
using V = std::vector<int64_t>;
static int n=0;
static void check(bool result) {
    if (!result) throw std::runtime_error("checkpoint invariant");
    ++n;
}
static V replay(const V& stream, int cap, int64_t target, int64_t pin, bool spread) {
    V pos;
    for (const auto x:stream) {
        pos.push_back(x);
        if (int(pos.size())<=cap) continue;
        std::vector<uint64_t> stamps(pos.begin(),pos.end());
        std::unique_ptr<bool[]> pins;
        if (pin) {
            pins=std::make_unique<bool[]>(pos.size());
            for (size_t j=0;j<pos.size();++j) pins[j]=pos[j]==pin;
        }
        experiment::protect(pos,cap,target,16384,nullptr,pins);
        const auto v=spread ? conv_cache::spread_victim(pos.data(),stamps.data(),pos.size(),cap,nullptr,pins.get())
                            : conv_cache::eviction_victim(stamps.data(),pos.size(),cap,nullptr,pins.get());
        check(v<pos.size());
        pos.erase(pos.begin()+v);
        check(pos.back()==x && pos.front()==stream.front());
    }
    return pos;
}
int main() {
    using namespace std::literals;
    check(experiment::outcome(42,-1,true)=="hit"sv);
    check(experiment::outcome(0,-1,true)=="live_unknown"sv);
    check(experiment::outcome(0,0,true)=="no_live_prefix"sv);
    check(experiment::outcome(0,10,true)=="shared_without_restore"sv);
    check(experiment::outcome(0,10,false)=="checkpointing_off"sv);
    const bool tail[]={false,false,true,false,false};
    std::unique_ptr<bool[]> pins;
    const V lengths{10,80,100,130,200};
    experiment::protect(lengths,4,100,0,nullptr,pins);
    check(!pins);
    experiment::protect(lengths,4,100,20,tail,pins);
    check(pins && pins[1] && !pins[2] && !pins[3]);
    experiment::protect(lengths,4,130,20,nullptr,pins);
    check(!pins[3]);
    check(experiment::common({}, {})==0);
    check(experiment::common({1,2}, {1,2,3})==2);
    check(experiment::common({1,2}, {1,3,2})==1);
    check(experiment::interior({},100)==0);
    check(experiment::interior({1,2},100)==2);
    check(experiment::interior({1,90,110,200},100)==1);
    check(experiment::interior({1,2,200},100)==3);
    for(bool spread:{false,true}) {
        for(int d:{0,1,83,255,512,1280}) {
            V periodic{16384+d,32768+d,49152+d,65536+d,81920+d,98299};
            check(replay(periodic,4,49152,0,spread)==V({16384+d,49152+d,65536+d,98299}));
            V stream{8019,16384+d,32768+d,49152+d,65536+d,81920+d,98299};
            for(int cap:{2,3,4,5}) {
                auto p=replay(stream,cap,49152,0,spread);
                auto has=[&](int64_t x){return std::find(p.begin(),p.end(),x)!=p.end();};
                check(int(p.size())==cap);
                if(cap>=3)check(has(49152+d));
                if(cap>=4)check(has(16384+d));
                if(cap>=3){
                    p=replay(stream,cap,49152,32768+d,spread);
                    check(has(32768+d));
                }
            }
        }
    }
    std::printf("%d checks passed\n",n);
}
