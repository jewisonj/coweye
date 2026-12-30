#include <cstdio>
#include "control_logic.h"
static Control c; static ControlIn in; static CeSettings s={50,600,25,50,0,250}; static uint32_t now=1000;
static void run(int ms){ for(int i=0;i<ms;i++){ c.step(in,s,now); now++; if(in.sincePhoneMs<0x7FFFFFFF) in.sincePhoneMs++; } }
static void phone(int v){ in.phoneConnected=true; in.sincePhoneMs=0; in.phoneSlider=v; }
#define CHECK(x) do{ if(!(x)){ printf("FAIL line %d: %s (target=%d fast=%d stop=%d lock=%d)\n",__LINE__,#x,c.target,c.fast,c.stopLatched,c.phoneLock); return 1;} }while(0)
int main(){
  run(10); CHECK(c.target==0);
  // hold right: slow
  in.btnR=true; run(500); CHECK(c.target==250);
  in.btnR=false; run(1); CHECK(c.target==0);
  // quick re-press: fast
  run(100); in.btnR=true; run(300); CHECK(c.target==500 && c.fast);
  // slow release, re-press after window: stays fast (latched)
  in.btnR=false; run(400); in.btnR=true; run(50); CHECK(c.target==500);
  // quick re-press again: back to slow
  in.btnR=false; run(100); in.btnR=true; run(50); CHECK(c.target==250 && !c.fast);
  // to fast, then change direction quickly: keeps fast by default, no toggle
  in.btnR=false; run(100); in.btnR=true; run(50); CHECK(c.fast);
  in.btnR=false; run(50); in.btnL=true; run(50); CHECK(c.target==-500 && c.fast);
  // with the setting, a direction change drops to slow
  s.flags=CE_SET_DIRCHANGE_SLOW; in.btnL=false; run(50); in.btnR=true; run(50); CHECK(c.target==250);
  s.flags=0; in.btnR=false; run(1000);
  // both buttons: zero until both released, and no toggle afterwards
  in.btnL=true; run(50); in.btnR=true; run(50); CHECK(c.target==0);
  in.btnL=false; run(50); CHECK(c.target==0);
  in.btnR=false; run(50); in.btnR=true; run(50); CHECK(c.target==250 && !c.fast);
  in.btnR=false; run(1000);
  // phone: must be seen at centre first
  phone(1000); run(50); CHECK(c.target==0);
  phone(0); run(20); phone(1000); run(50); CHECK(c.target==500 && c.phoneActive);
  phone(-500); run(50); CHECK(c.target==-250);
  // stale phone data drops to zero, resumes if it comes back quickly
  run(300); CHECK(c.target==0);
  phone(-500); run(10); CHECK(c.target==-250);
  // long gap: locked until centred
  run(1200); phone(-500); run(10); CHECK(c.target==0);
  phone(0); run(10); phone(600); run(10); CHECK(c.target==300);
  // finger button wins over phone, then phone needs re-centre
  in.btnL=true; for(int i=0;i<10;i++){ phone(600); run(20);} CHECK(c.target==-250);
  in.btnL=false; for(int i=0;i<10;i++){ phone(600); run(20);} CHECK(c.target==0);
  phone(0); run(20); phone(600); run(20); CHECK(c.target==300);
  // phone Stop latches; slider alone cannot clear it
  in.phoneStop=true; phone(600); run(20); CHECK(c.target==0 && c.stopLatched);
  in.phoneStop=false; phone(0); run(20); phone(600); run(20); CHECK(c.target==0 && c.stopLatched);
  // resume only at centre
  in.phoneResume=true; phone(600); run(20); CHECK(c.stopLatched);
  phone(0); run(20); in.phoneResume=false; CHECK(!c.stopLatched);
  phone(600); run(20); CHECK(c.target==300);
  // Stop button beats a held finger button; fresh press clears
  phone(0); run(20); in.btnR=true; run(300); CHECK(c.target==250);
  in.btnStop=true; run(20); CHECK(c.target==0);
  in.btnStop=false; run(200); CHECK(c.target==0 && c.stopLatched);
  in.btnR=false; run(500); in.btnR=true; run(20); CHECK(c.target==250 && !c.stopLatched);
  in.btnR=false; run(500);
  // disconnect drops phone
  phone(0); run(20); phone(800); run(20); CHECK(c.target==400); in.phoneConnected=false; run(1); CHECK(c.target==0);
  // invert
  s.flags=CE_SET_INVERT; in.btnL=true; run(20); CHECK(c.target==250);
  // sanitize
  CeSettings b={0,9,200,0,0xFF,9999}; b.sanitize(); CHECK(b.maxSpeedPct==5&&b.rampMs==100&&b.slowPct==100&&b.fastPct==5&&b.flags==3&&b.repressMs==600);
  printf("control tests passed\n"); return 0;
}
