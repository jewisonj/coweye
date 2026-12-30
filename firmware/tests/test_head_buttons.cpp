#include <cstdio>
#include "head_buttons.h"
#include "motion.h"
static HeadButtons b; static uint32_t now=1000; static HeadButtonsOut last, seen;
static void run(int ms,bool L,bool R,bool P){ seen=HeadButtonsOut(); for(int i=0;i<ms;i++){ last=b.step(L,R,P,now++);
  seen.stopTap|=last.stopTap; seen.setLeft|=last.setLeft; seen.setRight|=last.setRight; seen.clearLimits|=last.clearLimits; seen.pair|=last.pair; seen.powerOff|=last.powerOff; } }
#define CHECK(x) do{ if(!(x)){ printf("FAIL line %d: %s\n",__LINE__,#x); return 1;} }while(0)
static bool none(){ return !seen.stopTap&&!seen.setLeft&&!seen.setRight&&!seen.clearLimits&&!seen.pair&&!seen.powerOff; }
int main(){
  run(100,0,0,0); CHECK(last.jog==0 && none());
  run(500,1,0,0); CHECK(last.jog==-1 && none());
  run(10,0,0,0); CHECK(last.jog==0);
  run(500,0,1,0); CHECK(last.jog==1 && none());
  run(10,0,0,0);
  // tap Power = Stop, on release
  run(200,0,0,1); CHECK(none() && last.powerHolding); run(10,0,0,0); CHECK(seen.stopTap && !seen.powerOff);
  // a 2 s press is still a Stop, not power-off
  run(2000,0,0,1); CHECK(none()); run(10,0,0,0); CHECK(seen.stopTap);
  // 3 s hold = power off, once, and no Stop on release
  run(2999,0,0,1); CHECK(none()); run(5,0,0,1); CHECK(seen.powerOff); run(2000,0,0,1); CHECK(none()); run(10,0,0,0); CHECK(none());
  // Power then Left = set left on release; holding on for ages never powers off
  run(100,0,0,1); run(200,1,0,1); CHECK(none() && last.jog==0 && !last.powerHolding); run(10,0,0,1); CHECK(seen.setLeft && !seen.setRight);
  run(5000,0,0,1); CHECK(none()); run(10,0,0,0); CHECK(none());
  // Power then Right
  run(100,0,0,1); run(100,0,1,1); run(10,0,0,1); CHECK(seen.setRight && !seen.setLeft); run(10,0,0,0); CHECK(none());
  // two limits in one Power press
  run(100,0,0,1); run(100,1,0,1); run(10,0,0,1); CHECK(seen.setLeft); run(100,0,1,1); run(10,0,0,1); CHECK(seen.setRight); run(10,0,0,0);
  // Power then both = clear
  run(100,0,0,1); run(50,1,0,1); run(100,1,1,1); run(50,0,1,1); CHECK(none()); run(10,0,0,1); CHECK(seen.clearLimits && !seen.setLeft && !seen.setRight); run(10,0,0,0);
  // combo abandoned by releasing Power first: nothing set, and no jog until buttons released
  run(100,0,0,1); run(100,1,0,1); run(300,1,0,0); CHECK(none() && last.jog==0); run(10,0,0,0); run(50,1,0,0); CHECK(last.jog==-1); run(10,0,0,0);
  // Power pressed while jogging = Stop at once; jog does not resume; no limit set; no power off
  run(300,0,1,0); CHECK(last.jog==1); run(5,0,1,1); CHECK(seen.stopTap && last.jog==0); run(4000,0,1,1); CHECK(none()); run(300,0,1,0); CHECK(none() && last.jog==0);
  run(10,0,0,0); run(50,0,1,0); CHECK(last.jog==1); run(10,0,0,0);
  // both held: no jog, pair after 3 s, once; releasing one does not jog
  run(2990,1,1,0); CHECK(none() && last.jog==0); run(20,1,1,0); CHECK(seen.pair); run(3000,1,1,0); CHECK(none());
  run(300,1,0,0); CHECK(last.jog==0); run(10,0,0,0); run(50,1,0,0); CHECK(last.jog==-1); run(10,0,0,0);
  // roll from Left to Right through both: stops, no jog until released
  run(200,1,0,0); run(50,1,1,0); run(200,0,1,0); CHECK(last.jog==0 && none()); run(10,0,0,0);

  // ---- motion: local jog and local stop
  Motion m; MotionIn in={false,0,0,600,false,0};
  auto go=[&](int ms){ for(int i=0;i<ms;i++){ m.step(in,1); if(in.havePacket) in.sincePktMs=0; } };
  in.localJog=-JOG_PERMILLE; go(1000); CHECK(m.out==-JOG_PERMILLE && m.state==CE_STATE_RUN);       // works with no remote at all
  in.localJog=0; go(1000); CHECK(m.out==0);
  in.havePacket=true; in.target=0; go(50); in.target=800; go(1000); CHECK(m.out==800);                // remote driving
  in.localJog=JOG_PERMILLE; go(2000); CHECK(m.out==JOG_PERMILLE);                                    // head button wins
  in.localJog=0; go(1000); CHECK(m.out==0 && m.state==CE_STATE_WAIT_NEUTRAL);                        // remote must re-centre
  in.target=0; go(20); in.target=800; go(1000); CHECK(m.out==800);
  in.localStop=true; go(300); CHECK(m.out==0 && m.state==CE_STATE_STOPPED);                          // Stop wins over remote
  in.localStop=false; go(500); CHECK(m.out==0);
  in.localJog=JOG_PERMILLE; in.maxFwd=0; go(500); CHECK(m.out==0);                                   // jog respects travel limits
  in.faults=1; in.maxFwd=1000; go(500); CHECK(m.out==0 && m.state==CE_STATE_FAULT);                  // and faults
  printf("head button tests passed\n"); return 0;
}
