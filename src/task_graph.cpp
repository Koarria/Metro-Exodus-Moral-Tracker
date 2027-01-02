#include "task_graph.h"
#include <algorithm>
#include <limits>
#include <cstddef>
namespace tracker {
std::optional<std::string> task_string(Memory&,Addr,std::uint32_t,Edition);
namespace graph {
namespace {
#include "graph_catalog.inc"
#include "standard_graph_profile.inc"

// The two tables are deliberately independent. Standard uses its own actual
// vtables and callbacks, while the observation keys remain semantic EE IDs.
Addr profile_vt(Addr vt,Edition e){
    if(e==Edition::enhanced)return vt;
    auto i=standard_vtables.find(vt);return e==Edition::standard&&i!=standard_vtables.end()?i->second:0;
}
Addr callback_id(Addr rva,Edition e){
    if(e==Edition::enhanced)return rva;
    for(auto& c:standard_callbacks)if(c.second==rva)return c.first;
    return 0;
}
bool slots_ok(Memory& m,Addr b,const std::vector<Slots>& slots){
    for(auto& s:slots)if(pointer(m,b+s.vt+s.offset)!=b+s.rva)return false;
    return true;
}
bool extra_ok(Memory& m,Addr b,Kind kind,Edition e){
    if(e==Edition::standard)return true; // Standard checks all node types in code_ok.
    if(e!=Edition::enhanced)return false;
    for(auto& c:extra_checks)if(c.kind==kind){
        if(!slots_ok(m,b,c.slots))return false;
        for(auto& s:c.sigs)if(!verify(m,b,s))return false;
    }
    return true;
}
bool bit(int n){return n==0||n==1;}
bool active(int n){return n>=1&&n<=3;}
constexpr std::pair<Addr,std::size_t> layouts[]={
    {0x13cbd88,0x33},{0x141b660,0x32},{0x115a028,0x19},{signal,0x90},{sender,0x54},
    {0x13dcbd8,0x38},{locker,0x38},{0x13d6e98,0x53},{0x1407fb0,0x31},{0x115f1b0,0x39},{0x115bb08,0x73}};
bool in(const std::vector<Addr>& nodes,Addr n){return std::find(nodes.begin(),nodes.end(),n)!=nodes.end();}
bool has(const Edges& e,Edge x){return std::find(e.begin(),e.end(),x)!=e.end();}
std::optional<Node> observe(Memory& m,Addr b,unsigned idx,Addr a,int pos,Kind k,Edition e){
    auto [vt,size]=layouts[static_cast<unsigned>(k)];
    auto h=member(m,b,a,idx,vt,size,e);if(h.empty())return {};
    Node n{};n.pos=pos;n.kind=k;
    switch(k){
    case Kind::receiver:case Kind::sender:{
        auto value=task_string(m,b,at<std::uint32_t>(h,k==Kind::receiver?0x80:0x50),e);
        if(!value)return {};
        n.name=*value;if(k==Kind::receiver)n.enabled=h[0x30];break;
    }
    case Kind::select2:{
        const auto sub=profile_vt(0x1159ec8,e);
        if(!bit(h[0x70])||!bit(h[0x71])||!bit(h[0x72])||
           at<Addr>(h,0x50)!=b+sub||at<Addr>(h,0x58)!=a||at<Addr>(h,0x60)!=b+sub||at<Addr>(h,0x68)!=a||
           pointer(m,b+sub+0x50)!=b+(e==Edition::standard?0x74d80:0xa3d90))return {};
        n.automatic=h[0x70];n.selected=h[0x71];break;}
    case Kind::selector:n.selected=h[0x31];break;
    case Kind::objective:
        if(!bit(h[0x30])||!bit(h[0x31]))return {};
        n.completed=h[0x30];break;
    case Kind::and2:
        if(!bit(h[0x50])||!bit(h[0x51])||!bit(h[0x52]))return {};
        n.a=h[0x50];n.b=h[0x51];n.automatic=h[0x52];break;
    case Kind::player_trigger:case Kind::startgame:
        if(!bit(h[0x30]))return {};
        n.enabled=h[0x30];if(k==Kind::startgame)n.mode=h[0x38];break;
    case Kind::counter:
        n.current=at<std::int32_t>(h,0x10);n.initial=at<std::int32_t>(h,0x14);n.automatic=h[0x18];
        if(n.current==-2147483647)n.current=n.initial;
        break;
    default:n.flags=static_cast<int>(at<std::uint32_t>(h,0x34)&15);break;
    }
    if(member(m,b,a,idx,vt,size,e)!=h)return {};
    return n;
}
bool verify_route(Memory& m,Addr b,const std::vector<Addr>& nodes,const Route& r,Edition edition){
    if(r.source<0||std::size_t(r.source)>=nodes.size())return false;
    auto e=links(m,b,nodes[r.source],r.offset,edition);if(!e||(r.exact&&e->size()!=r.targets.size()))return false;
    for(auto& t:r.targets){
        if(t.pos<0||std::size_t(t.pos)>=nodes.size())return false;
        const Signature checks[]={{0x2c9454,"83493401c3"},{0x2c945c,"836134fec3"},{0xab5a4,"488b01ffa028020000"}};
        if(edition==Edition::enhanced)for(auto& sig:checks)if(t.callback==sig.rva&&!verify(m,b,sig))return false;
        if(!has(*e,{nodes[t.pos]+t.offset,t.callback}))return false;
    }
    return true;
}
std::optional<std::vector<Node>> group(Memory& m,Addr b,unsigned idx,const std::vector<Addr>& nodes,const Group& g,Edition edition){
    auto pos_ok=[&](int p){return p>=0&&std::size_t(p)<nodes.size();};
    for(auto& a:g.anchors){
        if(!pos_ok(a.pos))return {};
        auto n=observe(m,b,idx,nodes[a.pos],a.pos,a.kind,edition);
        if(!n||n->name!=a.name)return {};
    }
    std::set<Kind> checked;std::vector<Node> rows;
    for(auto& w:g.watches){
        if(!pos_ok(w.pos))return {};
        if(checked.insert(w.kind).second&&!extra_ok(m,b,w.kind,edition))return {};
        auto n=observe(m,b,idx,nodes[w.pos],w.pos,w.kind,edition);
        if(!n||(*w.name&&n->name!=w.name))return {};
        if(w.choices>=0&&(n->selected<0||n->selected>=w.choices))return {};
        if(w.initial!=-1&&(n->initial!=w.initial||n->automatic!=1))return {};
        if(w.automatic>=0&&n->automatic!=w.automatic)return {};
        if(w.mode>=0&&n->mode!=w.mode)return {};
        if(w.flags>=0&&(n->flags&14)!=(w.flags&14))n->flags=unknown;
        if(w.kind==Kind::objective){
            if(!pos_ok(w.receiver))return {};
            auto e=links(m,b,nodes[w.receiver],0x20,edition);if(!e)return {};
            const Edge expected{nodes[w.pos],0xe763c};
            if(w.fanout){
                unsigned exact=0;
                for(auto& r:g.routes)if(r.source==w.receiver&&r.offset==0x20&&r.exact)
                    for(auto& t:r.targets)if(t.pos==w.pos&&t.callback==0xe763c&&!t.offset)++exact;
                if(exact!=1||std::count(e->begin(),e->end(),expected)!=1)return {};
            }else if(*e!=Edges{expected})return {};
        }
        rows.push_back(std::move(*n));
    }
    for(auto& r:g.routes)if(!verify_route(m,b,nodes,r,edition))return {};
    return rows;
}
}
bool ptr(Addr a){return a>=0x10000&&a<0x800000000000ULL;}
bool read(Memory& m,Addr a,void* out,std::size_t n){return n==0||(ptr(a)&&n<=0x800000000000ULL-a&&m.read(a,out,n));}
Bytes bytes(Memory& m,Addr a,std::size_t n){Bytes data(n);if(!read(m,a,data.data(),n))data.clear();return data;}
Addr pointer(Memory& m,Addr a){Addr value=0;return read(m,a,&value,sizeof value)?value:0;}
Addr table_for(Edition e){return e==Edition::enhanced?table:e==Edition::standard?standard_table:0;}
bool code_ok(Memory& m,Addr b,Edition edition){
    if(edition==Edition::standard){
        for(auto& sig:standard_graph_signatures)if(!verify(m,b,sig))return false;
        return slots_ok(m,b,standard_graph_slots);
    }
    if(edition!=Edition::enhanced)return false;
    for(auto& s:task_signatures)if(!verify(m,b,s))return false;
    return slots_ok(m,b,task_slots);
}
namespace {
// Only differences verified against the installed patch_04 level files.
// All watched nodes retain their original indices and parameters except farm
// anchors/watches after the removed node, and the shifted non-moral anchors.
std::vector<Spec> standard_specs(const std::vector<Spec>& source){
    auto result=source;
    for(auto& sp:result){
        auto adjust=[&](Group& g){
            if(sp.id==0xd7f4b4){
                auto remap=[](int& p){if(p>=463)--p;};
                for(auto& an:g.anchors)remap(an.pos);
                for(auto& w:g.watches){remap(w.pos);remap(w.receiver);}
                for(auto& r:g.routes){remap(r.source);for(auto& t:r.targets)remap(t.pos);}
            }
            for(auto& a:g.anchors){
                if(sp.id==0xd6074&&a.pos==468)a.pos=466;
                if(sp.id==0x1ab5e5&&a.pos==1330)a.pos=1331;
                if(sp.id==0x1ab5e5&&a.pos==3311)a.pos=3315;
                if(sp.id==0xe549b3&&a.pos==748)a.pos=747;
            }
            g.anchors.erase(std::remove_if(g.anchors.begin(),g.anchors.end(),[&](const Anchor& a){
                return (sp.id==0x3e0d67&&a.pos==385)||(sp.id==0x180a4d2&&a.pos==84);
            }),g.anchors.end());
        };
        if(sp.id==0xd7f4b4)sp.count=3735;
        if(sp.id==0x3e0d67)sp.count=384;
        if(sp.id==0x180a4d2)sp.count=83;
        adjust(sp.main);for(auto& g:sp.optional)adjust(g);
    }
    return result;
}
}
const std::vector<Spec>& specs(const std::string& level,Edition edition){
    static const std::vector<Spec> empty;
    if(edition==Edition::standard){
        static const auto v=standard_specs(volga_specs),t=standard_specs(taiga_specs);
        return level=="m3/06_bridge"?v:level=="m3/12_valley"?t:empty;
    }
    if(edition!=Edition::enhanced)return empty;
    return level=="m3/06_bridge"?volga_specs:level=="m3/12_valley"?taiga_specs:empty;
}
std::optional<Header> header(Memory& m,Addr b,unsigned idx,Addr a,int expected,Edition edition){
    const auto registry=table_for(edition);
    if(!registry||idx>=table_size||pointer(m,b+registry+idx*8)!=a)return {};
    auto h=bytes(m,a,0x34);if(h.empty()||!active(h[0x30]))return {};
    auto count=at<std::uint16_t>(h,0x12),cap=at<std::uint16_t>(h,0x10);
    if(count!=expected||count<1||count>cap||cap>16384)return {};
    std::vector<Addr> nodes(count);
    if(!read(m,at<Addr>(h,8),nodes.data(),nodes.size()*8))return {};
    std::set<Addr> unique;
    for(auto n:nodes)if(!ptr(n)||!unique.insert(n).second)return {};
    if(pointer(m,b+registry+idx*8)!=a)return {};
    return Header{std::move(h),std::move(nodes)};
}
Bytes member(Memory& m,Addr b,Addr a,unsigned idx,Addr vt,std::size_t size,Edition edition){
    vt=profile_vt(vt,edition);if(!vt)return {};
    auto h=bytes(m,a,size);
    if(h.empty()||at<Addr>(h)!=b+vt||at<std::uint16_t>(h,0xc)!=idx)return {};
    return h;
}
std::optional<Edges> links(Memory& m,Addr b,Addr a,Addr offset,Edition edition){
    auto h=bytes(m,a+offset,12);if(h.empty())return {};
    auto p=at<Addr>(h);auto cap=at<std::uint16_t>(h,8),count=at<std::uint16_t>(h,10);
    if(count>cap||cap>512||count>64||(count&&!ptr(p)))return {};
    auto raw=bytes(m,p,std::size_t(count)*16);
    if(raw.size()!=std::size_t(count)*16||bytes(m,a+offset,12)!=h||bytes(m,p,raw.size())!=raw)return {};
    Edges out;
    for(unsigned i=0;i<count;++i){
        auto cb=at<Addr>(raw,i*16+8);
        const auto end=edition==Edition::standard?0x103427c:0x104547c;
        out.emplace_back(at<Addr>(raw,i*16),cb>=b+0x1000&&cb<b+end?callback_id(cb-b,edition):0);
    }
    return out;
}
std::optional<Observed> inspect(Memory& m,Addr b,unsigned idx,Addr a,const Spec& s,Edition edition){
    auto h=header(m,b,idx,a,s.count,edition);if(!h)return {};
    auto rows=group(m,b,idx,h->nodes,s.main,edition);if(!rows)return {};
    for(auto& g:s.optional){auto extra=group(m,b,idx,h->nodes,g,edition);if(extra)rows->insert(rows->end(),extra->begin(),extra->end());}
    auto verify_h=header(m,b,idx,a,s.count,edition);
    if(!verify_h||!(*verify_h==*h))return {};
    if(edition==Edition::standard&&s.id==0xd7f4b4)for(auto& n:*rows)if(n.pos>=462)++n.pos;
    return Observed{s.id,a,idx,s.count,std::move(*rows)};
}
int field(const std::vector<Observed>& rows,Addr id,int pos,Kind kind,Field field){
    const Node* found=nullptr;unsigned graphs=0;
    for(auto& r:rows)if(r.id==id){
        ++graphs;
        for(auto& n:r.nodes)if(n.pos==pos){if(found||n.kind!=kind)return unknown;found=&n;}
    }
    if(graphs!=1||!found)return unknown;
    switch(field){
    case Field::flags:return found->flags;
    case Field::selected:return found->selected;
    case Field::completed:return found->completed;
    case Field::enabled:return bit(found->enabled)?found->enabled:unknown;
    case Field::current:return found->current;
    case Field::a:return found->a;
    case Field::b:return found->b;
    case Field::automatic:return found->automatic;
    case Field::mode:return found->mode;
    }
    return unknown;
}
namespace {
void adverse(Memory& m,Addr b,unsigned idx,const std::vector<Addr>& nodes,Addr cnt,Caspian& result,Edition edition){
    std::map<std::string,std::vector<std::pair<Addr,int>>> receivers;
    for(auto node:nodes){
        auto r=member(m,b,node,idx,signal,0x90,edition);if(r.empty())continue;
        auto name=task_string(m,b,at<std::uint32_t>(r,0x80),edition);
        if(name&&(fail_signals.count(*name)||*name=="_glob_slave_killed_by_player"))receivers[*name].emplace_back(node,r[0x30]);
    }
    std::map<Addr,std::vector<std::pair<std::string,bool>>> groups;
    for(auto& [name,key]:fail_signals){
        auto& hits=receivers[name];if(hits.size()!=1)continue;
        auto [node,enabled]=hits[0];if(!bit(enabled))continue;
        auto e=links(m,b,node,0x20,edition);if(!e||e->size()!=1||(*e)[0].second!=0xa0770)continue;
        auto l=(*e)[0].first;if(!in(nodes,l))continue;
        auto raw=member(m,b,l,idx,locker,0x38,edition);if(raw.empty())continue;
        auto flag=at<std::uint32_t>(raw,0x34)&15;
        if((flag!=2&&flag!=3)||(flag==3&&enabled!=0))continue;
        e=links(m,b,l,0x20,edition);if(!e||e->size()!=2||!has(*e,{node,0xab524}))continue;
        Addr hh=0;for(auto& x:*e)if(x.second==0x25708c&&in(nodes,x.first))hh=x.first;
        if(!hh||member(m,b,hh,idx,hub,0x30,edition).empty())continue;
        e=links(m,b,hh,0x20,edition);
        if(!e||e->size()!=1||(*e)[0].second!=0xab5a4||!in(nodes,(*e)[0].first)||
           (edition==Edition::enhanced&&(pointer(m,b+sender+0x228)!=b+0x6cd1f0||!verify(m,b,{0xab5a4,"488b01ffa028020000"}))))continue;
        auto snd=member(m,b,(*e)[0].first,idx,sender,0x54,edition);if(snd.empty())continue;
        auto n=task_string(m,b,at<std::uint32_t>(snd,0x50),edition);if(!n||*n!="bad_karma_track")continue;
        groups[hh].emplace_back(key,flag==3);
    }
    Addr failure_hub=0;
    for(auto& [h,rows]:groups)if(rows.size()==fail_signals.size()){
        if(failure_hub)return;
        failure_hub=h;
    }
    if(!failure_hub)return;
    for(auto& [key,locked]:groups[failure_hub])if(locked)result.failures.insert(key);
    auto& hits=receivers["_glob_slave_killed_by_player"];
    if(hits.size()!=1||!bit(hits[0].second))return;
    auto e=links(m,b,hits[0].first,0x20,edition);
    if(!e||e->size()!=2||!has(*e,{failure_hub,0x25708c}))return;
    Addr d=0;for(auto& x:*e)if(x.second==0xa0a50&&in(nodes,x.first))d=x.first;
    if(!d)return;
    auto raw=member(m,b,d,idx,delay,0x4a,edition);
    if(raw.empty()||raw[0x48]!=5||raw[0x49]||at<Addr>(raw,0x10))return;
    auto a=links(m,b,d,0x20,edition),c=links(m,b,d,0x30,edition);if(!a||!c)return;
    std::set<Edge> out(a->begin(),a->end());out.insert(c->begin(),c->end());
    if(out.size()!=2||!out.count({cnt,0xab524}))return;
    Addr add=0;for(auto& x:out)if(x.second==0xe763c&&x.first!=cnt&&in(nodes,x.first))add=x.first;
    if(!add)return;
    auto action=member(m,b,add,idx,0x1414f08,0x48,edition);
    if(action.empty()||at<std::int32_t>(action,0x38)!=-1||member(m,b,add,idx,0x1414f08,0x48,edition)!=action)return;
    result.negative_route=edition==Edition::standard|| (pointer(m,b+counter+0x238)==b+0xa0350&&pointer(m,b+delay+0x230)==b+0x2c96fc&&
        verify(m,b,{0xa0350,"8b41103d0100008075038b4114ffc080791800894110"})&&
        verify(m,b,{0x2c9829,"488d4b20e88e1e360083c7ff75f2"}));
}
}
std::optional<Caspian> inspect_caspian(Memory& m,Addr b,unsigned idx,Addr a,Edition edition){
    auto h=header(m,b,idx,a,87,edition);if(!h||at<std::uint16_t>(h->raw,0x10)>1024)return {};
    auto& nodes=h->nodes;
    // Group by exact shared award hub and decrement counter, with unique named paths.
    struct Row{int weight;bool locked;};
    std::map<std::pair<Addr,Addr>,std::map<std::string,std::vector<Row>>> candidates;
    for(auto node:nodes){
        auto r=member(m,b,node,idx,signal,0x90,edition);if(r.empty())continue;
        auto name=task_string(m,b,at<std::uint32_t>(r,0x80),edition);
        if(!name||!bonus_signals.count(*name))continue;
        auto [key,weight]=bonus_signals.at(*name);
        auto e=links(m,b,node,0x20,edition);if(!e||e->size()!=1||(*e)[0].second!=0xa0770)continue;
        Addr l=(*e)[0].first;if(!in(nodes,l))continue;
        auto lock=member(m,b,l,idx,locker,0x38,edition);if(lock.empty())continue;
        auto flag=at<std::uint32_t>(lock,0x34)&15;if(flag!=2&&flag!=3)continue;
        e=links(m,b,l,0x20,edition);if(!e||e->size()!=3||!has(*e,{node,0xab524}))continue;
        Addr d=0;unsigned ds=0;for(auto& x:*e)if(x.second==0xa0a50&&in(nodes,x.first)){d=x.first;++ds;}
        if(ds!=1)continue;
        auto raw=member(m,b,d,idx,delay,0x4a,edition);
        if(raw.empty()||raw[0x48]!=weight||raw[0x49]||at<Addr>(raw,0x10))continue;
        e=links(m,b,d,0x30,edition);if(!e||e->size()!=1||(*e)[0].second!=0x25708c)continue;
        auto hh=(*e)[0].first;if(!in(nodes,hh)||member(m,b,hh,idx,hub,0x30,edition).empty())continue;
        e=links(m,b,hh,0x20,edition);if(!e||e->size()!=2)continue;
        Addr cnt=0,add=0;unsigned cs=0,as=0;
        for(auto& x:*e)if(x.second==0xab568&&in(nodes,x.first)&&!member(m,b,x.first,idx,counter,0x44,edition).empty()){cnt=x.first;++cs;}
        if(cs!=1)continue;
        for(auto& x:*e)if(x.second==0xe763c&&x.first!=cnt&&in(nodes,x.first)){add=x.first;++as;}
        if(as!=1)continue;
        auto action=member(m,b,add,idx,0x1414f08,0x48,edition);
        if(action.empty()||at<std::int32_t>(action,0x38)!=1||member(m,b,add,idx,0x1414f08,0x48,edition)!=action)continue;
        if(!bit(r[0x30])||(flag==3&&r[0x30]!=0))continue;
        candidates[{hh,cnt}][key].push_back({weight,flag==3});
    }
    std::optional<Caspian> result;
    for(auto& [ids,rows]:candidates){
        if(rows.size()!=bonus_signals.size())continue;
        bool unique=true;for(auto& x:rows)unique&=x.second.size()==1;
        if(!unique)continue;
        auto c=member(m,b,ids.second,idx,counter,0x44,edition);
        if(c.empty()||at<std::int32_t>(c,0x14)!=70||at<std::int32_t>(c,0x40)!=0||c[0x18]!=1)continue;
        if(result)return {};
        Caspian v;v.address=a;v.index=idx;v.remaining=at<std::int32_t>(c,0x10);
        if(v.remaining==-2147483647)v.remaining=70;
        for(auto& [key,r]:rows)if(r[0].locked)v.positive[key]=r[0].weight;
        adverse(m,b,idx,nodes,ids.second,v,edition);
        result=std::move(v);
    }
    auto h2=header(m,b,idx,a,87,edition);
    if(!h2||!(*h2==*h))return {};
    return result;
}
}
}
