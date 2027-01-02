#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "tracker_win.h"
#include "tasks.h"
#include <mutex>
#include <optional>
#include <cstring>

namespace {
struct Shared {std::mutex mutex;tracker::View view;};
Shared& shared(){static auto* p=new Shared;return *p;}
void publish(tracker::View v){auto& s=shared();std::lock_guard<std::mutex> g(s.mutex);s.view=std::move(v);}
struct ProcessMemory : tracker::Memory{
    bool read(tracker::Addr a,void* out,std::size_t n) override{
        SIZE_T actual=0;
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<const void*>(a),out,n,&actual)&&actual==n;
    }
};
DWORD WINAPI worker(void*){
    try{
        ProcessMemory mem;auto base=reinterpret_cast<tracker::Addr>(GetModuleHandleW(nullptr));
        const auto edition=tracker::detect_edition(mem,base);
        if(edition==tracker::Edition::unknown){
            tracker::View v;v.state=tracker::State::incompatible;publish(v);return 0;
        }
        std::optional<tracker::Snapshot> last,shown;
        tracker::TaskReader tasks;
        std::string level;tracker::Addr player=0;ULONGLONG since=0;
        for(;;){
            tracker::Snapshot stable;bool ready=false;
            last.reset();
            for(int i=0;i<4;++i){
                tracker::Snapshot s;
                if(tracker::capture(mem,base,s)&&s.edition==edition){
                    if(last&&*last==s){stable=std::move(s);ready=true;break;}
                    last=std::move(s);
                }else last.reset();
                Sleep(150);
            }
            if(!ready){publish({});level.clear();player=0;shown.reset();tasks.reset();}
            else{
                if(level!=stable.level||player!=stable.player){
                    level=stable.level;player=stable.player;since=GetTickCount64();shown.reset();tasks.reset();
                }
                if(GetTickCount64()-since>=2500){
                    auto view=tracker::model(stable);
                    if(stable.edition==tracker::Edition::enhanced&&view.score_ready&&!tracker::tasks_for(view.level).empty()){
                        // Publish the point ledger immediately when it changes. The
                        // optional graph read cannot suppress the verified signed total.
                        if(!shown||!(*shown==stable))publish(view);
                        try{
                            auto marks=tasks.update(mem,base,stable,GetTickCount64());
                            // A reload during graph inspection invalidates attribution.
                            tracker::Snapshot after;
                            if(tracker::capture(mem,base,after)&&after==stable){
                                view.tasks=std::move(marks);
                                if(view.tasks.counter_verified&&view.estimated){
                                    view.estimated=false;
                                    if(view.score>=view.threshold)view.goal=METRO_TEXT("Ziel aktuell erreicht · ","Target currently reached · ")+std::to_string(view.score-view.threshold)+METRO_TEXT(" Reserve"," to spare");
                                }
                            }else {tasks.reset();publish({});shown.reset();Sleep(150);continue;}
                        }catch(...){tasks.reset();}
                    }else tasks.reset();
                    shown=stable;
                    publish(std::move(view));
                }else publish({});
            }
            Sleep(550);
        }
    }catch(...){try{publish({});}catch(...){}}
    return 0;
}
}
tracker::View tracker_view(){auto& s=shared();std::lock_guard<std::mutex> g(s.mutex);return s.view;}
void tracker_start() noexcept{
    HANDLE t=CreateThread(nullptr,0,worker,nullptr,0,nullptr);
    if(t)CloseHandle(t);
}
#ifdef METRO_RENDERER_TEST
void tracker_test_view(const tracker::View& v){publish(v);}
#endif
