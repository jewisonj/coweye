#include <cstdio>
#include <cmath>
#include <initializer_list>
#include "motion.h"
#include "travel.h"
// Simple motor: speed follows output with a lag. 50 turns/s at full output.
struct Sim {
  Motion m; Travel t; MotionIn in; double shaft=3.3; double speed=0; double tau=0.12; int encDir=1; bool encOk=true;
  Sim(){ in={true,0,0,600,false,0}; m.needNeutral=false; }
  uint16_t angle(){ double a=fmod(shaft*encDir,1.0); if(a<0)a+=1; return (uint16_t)(a*16384)&16383; }
  void tick(int target,int ramp){
    in.sincePktMs=0; in.target=target; in.rampMs=ramp;
    t.sample(encOk, angle(), 1); t.learn(m.out,1); t.limits(m.out, ramp);
    in.maxFwd=t.maxFwd; in.maxRev=t.maxRev; m.step(in,1);
    speed += ((m.out/1000.0)*50 - speed) * (0.001/tau); shaft += speed*0.001;
  }
  void run(int ms,int target,int ramp){ for(int i=0;i<ms;i++) tick(target,ramp); }
  double posTurns(){ return t.pos/16384.0; }
};
#define CHECK(c) do{ if(!(c)){ printf("FAIL line %d: %s\n",__LINE__,#c); return 1;} }while(0)
static int scenario(int encDir,int ramp,double tau,int speed){
  Sim s; s.encDir=encDir; s.tau=tau;
  s.run(50,0,ramp);
  CHECK(s.t.present && !s.t.bothSet());
  // no limits: free running, direction gets learned
  s.run(1500,300,ramp); CHECK(s.t.dir==encDir);
  s.run(2000,0,ramp);
  s.t.setLimit(true); double a=s.posTurns();
  s.run(4000,-600,ramp); s.run(3000,0,ramp);
  s.t.setLimit(false); double b=s.posTurns();
  CHECK(fabs(a-b)>40);
  double lo=fmin(a,b), hi=fmax(a,b);
  // bounce between the ends at the test speed and check for overshoot
  double worst=0, nearest=1e9;
  for(int k=0;k<4;k++){
    int tgt = (k%2)? -speed: speed;
    for(int i=0;i<12000;i++){ s.tick(tgt,ramp); double p=s.posTurns(); worst=fmax(worst,fmax(lo-p,p-hi)); }
    double p=s.posTurns(); double d=fmin(fabs(p-lo),fabs(p-hi)); nearest=fmin(nearest,d);
    CHECK(fabs(s.speed)<0.05);                 // stopped at the end
    if(d>=2.0) printf("k=%d p=%.2f lo=%.2f hi=%.2f out=%.0f maxF=%d maxR=%d vel=%.0f dir=%d\n",k,p,lo,hi,s.m.out,s.t.maxFwd,s.t.maxRev,s.t.vel,s.t.dir);
    CHECK(d<2.0);                              // and close to it
    CHECK(s.t.atFwd || s.t.atRev || d<1.0);
    CHECK(s.t.permille()>-60 && s.t.permille()<1060);
  }
  printf("  encDir %+d ramp %4d tau %.2f speed %4d: worst overshoot %.2f turns, stops %.2f turns from end\n",encDir,ramp,tau,speed,worst,nearest);
  CHECK(worst < (tau>0.2 ? 2.0 : 0.05));  // tau 0.30 is slower than LIMIT_LAG_MS assumes: some overshoot expected
  return 0;
}
int main(){
  for(int encDir: {1,-1}) for(int ramp: {100,600,3000}) for(double tau: {0.05,0.15,0.30}) for(int speed: {250,1000})
    if(scenario(encDir,ramp,tau,speed)) return 1;
  // encoder unplugged: flag keeps working; with limits taught it crawls
  { Sim s; s.encOk=false; s.run(2000,800,600); CHECK(!s.t.present && s.m.out==800); }
  { Sim s; s.run(1500,300,600); s.run(1500,0,600); s.t.setLimit(true); s.run(3000,500,600); s.run(2000,0,600); s.t.setLimit(false);
    s.run(100,0,600); CHECK(s.t.active);
    s.encOk=false; s.run(100,0,600); CHECK(!s.t.present && !s.t.trusted && !s.t.active);
    s.run(1500,-900,600); CHECK(s.m.out==-LIMIT_LOST_MAX_PERMILLE);
    s.encOk=true; s.run(1500,-900,600); CHECK(s.t.present && !s.t.trusted && s.m.out==-LIMIT_LOST_MAX_PERMILLE);
    s.run(2000,0,600); s.t.clearLimits(); s.run(1500,-900,600); CHECK(s.m.out==-900); }
  // garbage readings are ignored
  { Travel t; t.sample(true,1000,1); t.sample(true,1100,1); t.sample(true,9000,1); CHECK(t.pos==1100); t.sample(true,1200,1); CHECK(t.pos==1200 && t.present); }
  // wrap counting both ways
  { Travel t; t.sample(true,16000,1); for(int i=0;i<100;i++) t.sample(true,(16000+i*300)&16383,1); CHECK(t.pos==16000+99*300);
    for(int i=99;i>=-200;i--) t.sample(true,((16000+i*300)%16384+16384)%16384,1); CHECK(t.pos==16000-200*300); }
  // restore after power cycle: same turn, moved a little
  { Travel t; t.restore(5*16384+16000, 200); CHECK(t.pos==6*16384+200 && t.trusted);
    Travel u; u.restore(-3*16384+100, 16300); CHECK(u.pos==-4*16384+16300); }
  printf("travel tests passed\n"); return 0;
}
