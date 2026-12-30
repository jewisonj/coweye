#include <cstdio>
#include <cmath>
#include <cassert>
#include "motion.h"
static Motion m; static MotionIn in;
static void run(int ms){ for(int i=0;i<ms;i++){ m.step(in,1); in.sincePktMs++; } }
static void pkt(int target,int ramp=1000,bool stop=false){ in.havePacket=true; in.sincePktMs=0; in.target=target; in.rampMs=ramp; in.stopFlag=stop; }
static void drive(int ms,int target,int ramp=1000,bool stop=false){ for(int i=0;i<ms;i++){ if(i%20==0) pkt(target,ramp,stop); m.step(in,1); in.sincePktMs++; } }
#define CHECK(c) do{ if(!(c)){ printf("FAIL line %d: %s (out=%.1f state=%d)\n",__LINE__,#c,m.out,m.state); return 1;} }while(0)
int main(){
  in={false,0,0,1000,false,0};
  run(100); CHECK(m.out==0 && m.state==CE_STATE_NO_LINK);
  // non-zero command straight after boot is refused until neutral seen
  drive(300,500); CHECK(m.out==0 && m.state==CE_STATE_WAIT_NEUTRAL);
  drive(40,0); CHECK(m.state==CE_STATE_IDLE);
  // ramp: 1000 ms to full, so 500 permille takes 500 ms
  drive(250,500); CHECK(fabs(m.out-250)<2 && m.state==CE_STATE_RUN);
  drive(300,500); CHECK(m.out==500);
  // reversal passes through zero
  drive(500,-500); CHECK(fabs(m.out)<2);
  drive(600,-500); CHECK(m.out==-500);
  // link loss: holds for 150 ms then ramps at 500 ms-to-full rate
  pkt(-500,1000); run(150); CHECK(m.out==-500);
  run(125); CHECK(fabs(m.out+250)<5 && m.state==CE_STATE_NO_LINK);
  // link back inside 2 s: resumes
  drive(400,-500); CHECK(m.out==-500);
  // link lost for > 2 s: stops and needs neutral
  run(2200); CHECK(m.out==0);
  drive(300,-500); CHECK(m.out==0 && m.state==CE_STATE_WAIT_NEUTRAL);
  drive(40,0); drive(1100,1000); CHECK(m.out==1000);
  // Stop wins, fast ramp (200 ms from full), needs neutral afterwards
  drive(100,1000,1000,true); CHECK(fabs(m.out-500)<10 && m.state==CE_STATE_STOPPED);
  drive(150,1000,1000,true); CHECK(m.out==0);
  drive(200,1000); CHECK(m.out==0 && m.state==CE_STATE_WAIT_NEUTRAL);
  drive(40,0); drive(300,300,100); CHECK(m.out==300);
  // fault ramps down and needs neutral
  in.faults=CE_FAULT_DRIVER; drive(100,300,100); CHECK(m.out==0 && m.state==CE_STATE_FAULT);
  in.faults=0; drive(100,300,100); CHECK(m.out==0);
  drive(40,0); drive(100,300,100); CHECK(m.out==300);
  // silly ramp values are clamped, target clamped
  drive(400,0,100); CHECK(m.out==0); drive(50,2000,0); CHECK(fabs(m.out-500)<15);
  drive(200,2000,0); CHECK(m.out==1000);
  printf("motion tests passed\n"); return 0;
}
