"""CowEye head main board rev B (rev A + built-in pack charger, cell monitor, charge input, heater output): single source of truth for parts and nets.
Each part: ref, lib symbol, value, footprint, pins {pin number: net}, MPN etc.
Used by sch.py (schematic), board.py (PCB) and bom.py."""
import re

parts = []
BLOCKS = [
    ("BAT", "1  Battery input, fuse, reverse polarity, TVS, bulk"),
    ("BRG", "2  H-bridge: DRV8701P + 4 FETs + low-side shunt"),
    ("SNS", "3  In-line current amp, motor and bus voltage sense, temperatures"),
    ("CHP", "4  Hardware brake chopper: comparator, on-time limiter, gate drive, resistor"),
    ("PWR", "5  Logic power: diode-OR, hold-up, 60 V buck to 3.3 V, soft power latch"),
    ("MCU", "6  ESP32-S3-WROOM-1 and status LEDs"),
    ("ENC", "7  Shaft encoder (underside, on axis)"),
    ("IO",  "8  USB-C, user I/O header, test points"),
    ("CHG", "9  Pack charger: DC charge input, BQ25756 buck-boost, heater output"),
    ("MON", "10  Cell monitor and balancer: BQ76920 on the pack taps"),
]

FP = {
    "R0603": "Resistor_SMD:R_0603_1608Metric", "R1206": "Resistor_SMD:R_1206_3216Metric",
    "R0805": "Resistor_SMD:R_0805_2012Metric",
    "R2512": "Resistor_SMD:R_2512_6332Metric",
    "C0603": "Capacitor_SMD:C_0603_1608Metric", "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1210": "Capacitor_SMD:C_1210_3225Metric",
    "CP10": "Capacitor_SMD:CP_Elec_10x12.6",
    "FET": "Package_TO_SOT_SMD:TDSON-8-1",
    "SOT23": "Package_TO_SOT_SMD:SOT-23", "SOT236": "Package_TO_SOT_SMD:SOT-23-6",
    "TSOT236": "Package_TO_SOT_SMD:TSOT-23-6",
    "SMA": "Diode_SMD:D_SMA", "SMC": "Diode_SMD:D_SMC", "SOD123": "Diode_SMD:D_SOD-123",
    "SOD323": "Diode_SMD:D_SOD-323",
    "LED0603": "LED_SMD:LED_0603_1608Metric",
    "TP": "TestPoint:TestPoint_Pad_D1.5mm",
    "WIRE": "CowEye:WirePad_12AWG",
}


def P(ref, lib, val, fp, pins, mpn="", mfr="", price=0.0, dnp=False, blk="", desc=""):
    fp = FP.get(fp, fp)
    parts.append(dict(ref=ref, lib=lib, val=val, fp=fp, pins={str(k): v for k, v in pins.items()},
                      mpn=mpn, mfr=mfr, price=price, dnp=dnp, blk=blk, desc=desc))


def _rcode(v):
    m = re.match(r"^([\d.]+)([kMR]?)$", v)
    num, mult = m.group(1), (m.group(2) or "R").upper()
    if "." in num:
        a, b = num.split(".")
        return f"{a}{mult}{b}"
    return f"{num}{mult}"


_cnt = {"R": 3, "Q": 6}
def _ref(prefix):
    _cnt[prefix] = _cnt.get(prefix, 0) + 1
    return f"{prefix}{_cnt[prefix]}"


def R(val, a, b, blk, fp="R0603", mpn=None, mfr="Yageo", price=0.01, dnp=False, desc="", ref=None):
    if mpn is None:
        size = {"R0603": "0603", "R1206": "1206", "R0805": "0805"}[fp]
        mpn = f"RC{size}FR-07{_rcode(val)}L"
    P(ref or _ref("R"), "Device:R", val, fp, {1: a, 2: b}, mpn, mfr, price, dnp, blk, desc or "resistor 1%")


CAPS = {  # value: (footprint, mpn, mfr, price, description)
    "100n":      ("C0603", "CL10B104KB8NNNC", "Samsung", 0.01, "100 nF 50 V X7R"),
    "100n/100V": ("C0603", "GRM188R72A104KA35D", "Murata", 0.04, "100 nF 100 V X7R"),
    "1u":        ("C0603", "CL10B105KA8NNNC", "Samsung", 0.02, "1 uF 25 V X7R"),
    "10n":       ("C0603", "CL10B103KB8NNNC", "Samsung", 0.01, "10 nF 50 V X7R"),
    "1n":        ("C0603", "CL10B102KB8NNNC", "Samsung", 0.01, "1 nF 50 V X7R"),
    "2.2n/100V": ("C0603", "GRM188R72A222KA01D", "Murata", 0.03, "2.2 nF 100 V X7R"),
    "2.2u":      ("C0603", "CL10B225KO8NNNC", "Samsung", 0.04, "2.2 uF 16 V X7R"),
    "470n":      ("C0603", "CL10B474KO8NNNC", "Samsung", 0.02, "470 nF 16 V X7R"),
    "4.7u":      ("C0603", "CL10A475KP8NNNC", "Samsung", 0.03, "4.7 uF 10 V X5R"),
    "10u":       ("C0603", "CL10A106KP8NNNC", "Samsung", 0.04, "10 uF 10 V X5R"),
    "22u":       ("C0805", "CL21A226MPQNNNE", "Samsung", 0.08, "22 uF 10 V X5R"),
    "4.7u/100V": ("C1210", "GRM32DC72A475KE01L", "Murata", 0.45, "4.7 uF 100 V X7S"),
}
def C(val, a, b, blk, dnp=False, ref=None):
    fp, mpn, mfr, price, desc = CAPS[val]
    P(ref or _ref("C"), "Device:C", val, fp, {1: a, 2: b}, mpn, mfr, price, dnp, blk, desc)


def TP(net, blk="IO", name=None):
    P(_ref("TP"), "Connector:TestPoint", name or net, "TP", {1: net}, "", "", 0, False, blk, "test pad")


GND, V33, VBUS = "GND", "+3V3", "VBUS"
FETMPN = dict(mpn="CSD18540Q5B", mfr="Texas Instruments", price=1.70, desc="N-FET 60 V 1.8 mOhm SON 5x6")
def FET(ref, g, d, s, blk):
    P(ref, "Transistor_FET:CSD18540Q5B", "CSD18540Q5B", "FET", {4: g, 5: d, 1: s, 2: s, 3: s}, blk=blk, **FETMPN)
def NFET(g, d, s, blk):
    P(_ref("Q"), "Transistor_FET:2N7002", "2N7002", "SOT23", {1: g, 3: d, 2: s}, "2N7002,215", "Nexperia", 0.03, blk=blk, desc="N-FET 60 V small signal")
def DSIG(a, k, blk):
    P(_ref("D"), "Device:D", "1N4148W", "SOD123", {1: k, 2: a}, "1N4148W-7-F", "Diodes Inc", 0.02, blk=blk, desc="switching diode, low leakage")
def DSCH(a, k, blk, big=False):
    if big:
        P(_ref("D"), "Device:D_Schottky", "B160", "SMA", {1: k, 2: a}, "B160-13-F", "Diodes Inc", 0.12, blk=blk, desc="Schottky 60 V 1 A SMA")
    else:
        P(_ref("D"), "Device:D_Schottky", "PMEG6010", "Diode_SMD:D_SOD-123F", {1: k, 2: a}, "PMEG6010CEH,115", "Nexperia", 0.10, blk=blk,
          desc="Schottky 60 V 1 A SOD-123F")
def DZ(val, k, a, blk, mpn):
    P(_ref("D"), "Device:D_Zener", val, "SOD123", {1: k, 2: a}, mpn, "Diodes Inc", 0.03, blk=blk, desc="zener " + val)
def ESD(net, blk):
    P(_ref("D"), "Device:D_TVS", "PESD5V0S1BL", "SOD323", {1: net, 2: GND}, "PESD5V0S1BL,115", "Nexperia", 0.04, blk=blk, desc="ESD diode 5 V bidirectional")
HYB = dict(mpn="EEH-ZS1H271P", mfr="Panasonic", price=1.90, desc="hybrid polymer 270 uF 50 V, 10 x 16.5 (confirm stock, land pattern)")
def CBULK(a, blk):
    P(_ref("C"), "Device:C_Polarized", "270u 50V", "CP10", {1: a, 2: GND}, blk=blk, **HYB)

# reserve first references for the polarised caps so C1..C5 are the big ones
# ------------------------------------------------------------------ 1 battery input
P("J1", "Connector_Generic:Conn_01x01", "BAT+", "WIRE", {1: "VBAT_P"}, blk="BAT", desc="solder pad, 12 AWG lead from dock + contact")
P("J2", "Connector_Generic:Conn_01x01", "BAT-", "WIRE", {1: "BAT_N"}, blk="BAT", desc="solder pad, 12 AWG lead from dock - contact")
P("J3", "Connector_Generic:Conn_02x04_Odd_Even", "PACK TH/ID/C1-C4", "Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical",
  {1: "PACK_TH_RAW", 2: "PACK_ID", 3: "TAP_C1", 4: "TAP_C2", 5: "TAP_C3", 6: "TAP_C4", 7: GND, 8: GND}, blk="BAT",
  desc="pads for the pack signal leads from the dock: thermistor, ID, cell taps C1-C4 (wire, no header fitted)")
P("F1", "Device:Fuse", "40A", "CowEye:Fuse_Littelfuse_456", {1: "VBAT_P", 2: VBUS}, "0456040.DR", "Littelfuse", 1.80, blk="BAT",
  desc="SMD fuse 40 A NANO2 456 series")
FET("Q5", "RP_GATE", "BAT_N", GND, "BAT")
R("1M", VBUS, "RP_GATE", "BAT")
DZ("12V", "RP_GATE", GND, "BAT", "BZT52C12-7-F")
C("10n", "RP_GATE", GND, "BAT")
P("D2", "Device:D_TVS", "SMCJ26A", "SMC", {1: VBUS, 2: GND}, "SMCJ26A", "Littelfuse", 0.40, blk="BAT", desc="TVS 26 V standoff 1500 W (unidirectional, cathode to VBUS)")
_cnt["D"] = 2
for _ in range(4):
    CBULK(VBUS, "BAT")
TP(VBUS, "BAT"); TP(GND, "BAT")

# ------------------------------------------------------------------ 2 H-bridge
P("U1", "CowEye:DRV8701P", "DRV8701P", "Package_DFN_QFN:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm_ThermalVias",
  {1: VBUS, 2: "VCP", 3: "CPH", 4: "CPL", 5: GND, 6: "DRV_VREF", 7: "AVDD", 8: "DVDD", 9: "DRV_nFAULT", 10: "DRV_SNSOUT",
   11: "DRV_SO", 12: "IDRIVE", 13: "DRV_nSLEEP", 14: "DRV_IN2", 15: "DRV_IN1", 16: GND, 17: "GH1", 18: "SH1", 19: "GL1",
   20: "SN_K", 21: "SP_K", 22: "GL2", 23: "SH2", 24: "GH2", 25: GND},
  "DRV8701PRGER", "Texas Instruments", 2.40, blk="BRG", desc="H-bridge gate driver, 45 V, IN1/IN2 inputs")
FET("Q1", "GH1", VBUS, "SH1", "BRG")
FET("Q2", "GL1", "SH1", "SENSE_P", "BRG")
FET("Q3", "GH2", VBUS, "SH2", "BRG")
FET("Q4", "GL2", "SH2", "SENSE_P", "BRG")
SHUNT = dict(mpn="CSS2H-2512R-L100F", mfr="Bourns", price=0.60, desc="shunt 1 mOhm 1 % 2512 (confirm MPN/power rating)")
P("R1", "Device:R", "1m", "R2512", {1: "SENSE_P", 2: GND}, blk="BRG", **SHUNT)
R("0", "SENSE_P", "SP_K", "BRG", desc="Kelvin tap at shunt pad")
R("0", GND, "SN_K", "BRG", desc="Kelvin tap at shunt pad")
C("1n", "SP_K", "SN_K", "BRG")
C("100n/100V", VBUS, GND, "BRG")
C("1u", "VCP", VBUS, "BRG")
C("100n/100V", "CPH", "CPL", "BRG")
C("1u", "AVDD", GND, "BRG")
C("1u", "DVDD", GND, "BRG")
R("200k", "IDRIVE", GND, "BRG", desc="gate drive 25 mA source / 50 mA sink")
for _ in range(4):
    C("4.7u/100V", VBUS, GND, "BRG")
C("100n/100V", VBUS, GND, "BRG")
C("100n/100V", VBUS, GND, "BRG")
R("33k", "ILIM_PWM", "DRV_VREF", "BRG", desc="VREF = 0.77 V at 100 % duty = 36 A chop")
R("10k", "DRV_VREF", GND, "BRG")
C("1u", "DRV_VREF", GND, "BRG")
R("10k", V33, "DRV_nFAULT", "BRG")
R("1k", "DRV_EN", "STOP_A", "BRG", desc="enable goes out through the stop-switch loop")
R("100k", "DRV_nSLEEP", GND, "BRG")
R("10k", "DRV_nSLEEP", "STOP_SENSE", "BRG")
R("2.2", "SH1", "SNUB1", "BRG", fp="R0805", dnp=True, desc="snubber, fit if ringing")
C("2.2n/100V", "SNUB1", GND, "BRG", dnp=True)
R("2.2", "SH2", "SNUB2", "BRG", fp="R0805", dnp=True, desc="snubber, fit if ringing")
C("2.2n/100V", "SNUB2", GND, "BRG", dnp=True)
P("J4", "Connector_Generic:Conn_01x01", "MOTOR A", "WIRE", {1: "MOT_A"}, blk="BRG", desc="solder pad, 12 AWG motor lead")
P("J5", "Connector_Generic:Conn_01x01", "MOTOR B", "WIRE", {1: "SH2"}, blk="BRG", desc="solder pad, 12 AWG motor lead")
C("100n/100V", "MOT_A", GND, "BRG")
C("100n/100V", "SH2", GND, "BRG")
C("100n/100V", "MOT_A", "SH2", "BRG")
TP("DRV_SO", "BRG"); TP("DRV_SNSOUT", "BRG"); TP("DRV_IN1", "BRG"); TP("DRV_IN2", "BRG")

# ------------------------------------------------------------------ 3 sensing
P("R2", "Device:R", "1m", "R2512", {1: "SH1", 2: "MOT_A"}, blk="SNS", **SHUNT)
R("0", "SH1", "INA_P", "SNS", desc="Kelvin tap at shunt pad")
R("0", "MOT_A", "INA_N", "SNS", desc="Kelvin tap at shunt pad")
P("U2", "Amplifier_Current:INA240A1PW", "INA240A1", "Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
  {2: "INA_P", 3: "INA_N", 5: V33, 1: GND, 4: GND, 6: GND, 7: V33, 8: "INA_OUT"},
  "INA240A1PWR", "Texas Instruments", 1.50, blk="SNS", desc="bidirectional current amp, gain 20, 1.65 V = 0 A, 20 mV/A")
C("100n", V33, GND, "SNS")
R("1k", "INA_OUT", "I_MOTOR", "SNS")
C("10n", "I_MOTOR", GND, "SNS")
R("100k", "MOT_A", "MOT_A_SNS", "SNS"); R("8.2k", "MOT_A_SNS", GND, "SNS"); C("10n", "MOT_A_SNS", GND, "SNS")
R("100k", "SH2", "MOT_B_SNS", "SNS"); R("8.2k", "MOT_B_SNS", GND, "SNS"); C("10n", "MOT_B_SNS", GND, "SNS")
R("1M", VBUS, "VBAT_SNS", "SNS"); R("91k", "VBAT_SNS", GND, "SNS"); C("10n", "VBAT_SNS", GND, "SNS")
P("RT1", "Device:Thermistor_NTC", "10k NTC", "R0603", {1: "NTC_BOARD", 2: GND}, "NCP18XH103F03RB", "Murata", 0.08, blk="SNS",
  desc="board temperature, beside FETs and brake resistor")
R("10k", V33, "NTC_BOARD", "SNS"); C("100n", "NTC_BOARD", GND, "SNS")
P("J8", "Connector_Generic:Conn_01x02", "MOTOR NTC", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
  {1: "NTC_MOTOR_RAW", 2: GND}, blk="SNS", desc="pads for the 10k NTC lead pair from the motor end cap")
R("10k", V33, "NTC_MOTOR_RAW", "SNS"); R("1k", "NTC_MOTOR_RAW", "NTC_MOTOR", "SNS"); C("100n", "NTC_MOTOR", GND, "SNS")
R("1M", "PACK_TH_RAW", "PACK_TH", "SNS", desc="pack thermistor is biased by the charger TS network (block 9); ADC reads 2/3 of the TS voltage")
R("2M", "PACK_TH", GND, "SNS"); C("100n", "PACK_TH", GND, "SNS")
TP("PACK_ID", "SNS")

# ------------------------------------------------------------------ 4 brake chopper
P("U3", "CowEye:TLV7022", "TLV7022", "Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
  {1: "CHOP_OV", 2: "VHALF", 3: "OV_DIV", 4: GND, 5: "CT_TH", 6: "CHOP_CT", 7: "CHOP_OK", 8: V33},
  "TLV7022PWR", "Texas Instruments", 0.55, blk="CHP", desc="dual nanopower comparator, open drain")
C("100n", V33, GND, "CHP")
R("1M", VBUS, "OV_DIV", "CHP", desc="on 24.7 V / off 23.7 V")
R("73.2k", "OV_DIV", GND, "CHP")
R("3.3M", "CHOP_OV", "OV_DIV", "CHP", desc="1 V hysteresis")
C("1n", "OV_DIV", GND, "CHP")
R("100k", V33, "VHALF", "CHP"); R("100k", "VHALF", GND, "CHP"); C("100n", "VHALF", GND, "CHP")
R("10k", V33, "CHOP_OV", "CHP")
R("10k", V33, "CHOP_OK", "CHP")
DSIG("CHOP_OV", "CT_CHG", "CHP")
R("226k", "CT_CHG", "CHOP_CT", "CHP", desc="about 0.5 s of on-time to lockout")
R("4.7M", "CHOP_CT", GND, "CHP", desc="about 12 s lockout")
C("2.2u", "CHOP_CT", GND, "CHP")
R("1M", V33, "CT_TH", "CHP"); R("301k", "CT_TH", GND, "CHP"); R("432k", "CHOP_OK", "CT_TH", "CHP")
NFET("CHOP_OV", "CHOP_N1", "CHOP_N2", "CHP")
NFET("CHOP_OK", "CHOP_N2", GND, "CHP")
P("Q9", "Transistor_BJT:MMBT3906", "MMBT5401", "SOT23", {1: "CHOP_PB", 2: VBUS, 3: "CHOP_PC"}, "MMBT5401-7-F", "Diodes Inc", 0.04,
  blk="CHP", desc="PNP 150 V level shifter")
R("22k", VBUS, "CHOP_PB", "CHP"); R("10k", "CHOP_PB", "CHOP_N1", "CHP")
R("470", "CHOP_PC", "CHOP_GD", "CHP", fp="R1206")
DZ("12V", "CHOP_GD", GND, "CHP", "BZT52C12-7-F")
R("4.7k", "CHOP_GD", GND, "CHP")
P("Q10", "Transistor_BJT:MMBT3906", "MMBT3906", "SOT23", {1: "CHOP_GD", 2: "CHOP_GATE", 3: GND}, "MMBT3906-7-F", "Diodes Inc", 0.03,
  blk="CHP", desc="PNP gate turn-off")
DSIG("CHOP_GD", "CHOP_GATE", "CHP")
R("100k", "CHOP_GATE", GND, "CHP")
FET("Q6", "CHOP_GATE", "BRAKE_SW", GND, "CHP")
P("R3", "Device:R", "2R2 10W", "Resistor_THT:R_Axial_Power_L48.0mm_W12.5mm_P55.88mm", {1: "BRAKE_P", 2: "BRAKE_SW"},
  "SQP10AJB-2R2", "Yageo", 0.60, blk="CHP", desc="brake resistor 2.2 ohm 10 W cement wirewound, 10 x 9 x 48")
P("F2", "Device:Fuse", "TCO 10A 128C", "CowEye:TCO_Pads_P5.08", {1: VBUS, 2: "BRAKE_P"},
  "SDF DF128S", "Cantherm", 0.61, blk="CHP", desc="axial thermal cut-off 128 C 10 A, strapped to the brake resistor body, leads to these pads (hand fitted)")
DSCH("BRAKE_SW", VBUS, "CHP", big=True)
R("100k", "CHOP_OV", "CHOP_ACTIVE", "CHP"); R("100k", "CHOP_OK", "CHOP_OK_MCU", "CHP")
TP("CHOP_GATE", "CHP"); TP("CHOP_CT", "CHP")

# ------------------------------------------------------------------ 5 logic power
DSCH(VBUS, "VLOGIC", "PWR")
DSCH("USB_5V", "VLOGIC", "PWR")
CBULK("VLOGIC", "PWR")
C("4.7u/100V", "VLOGIC", GND, "PWR")
P("U4", "Regulator_Switching:LMR16006YQ", "LMR16006X", "TSOT236",
  {5: "VLOGIC", 4: "BUCK_EN", 2: GND, 1: "BUCK_CB", 6: "BUCK_SW", 3: "BUCK_FB"},
  "LMR16006XDDCR", "Texas Instruments", 1.30, blk="PWR", desc="60 V 0.6 A buck, 700 kHz")
C("100n", "BUCK_CB", "BUCK_SW", "PWR")
DSCH(GND, "BUCK_SW", "PWR")
P("L1", "Device:L", "22u", "Inductor_SMD:L_Bourns-SRN4018", {1: "BUCK_SW", 2: V33}, "SRN4018-220M", "Bourns", 0.35, blk="PWR",
  desc="22 uH shielded, about 1 A")
R("33.2k", V33, "BUCK_FB", "PWR"); R("10k", "BUCK_FB", GND, "PWR")
C("22u", V33, GND, "PWR"); C("22u", V33, GND, "PWR")
R("100k", "BUCK_EN", GND, "PWR")
C("4.7u", "BUCK_EN", GND, "PWR", )
R("100k", "VLOGIC", "PWR_BTN_A", "PWR", desc="current-limited feed to the power button")
DZ("5V6", "PWR_BTN", GND, "PWR", "BZT52C5V6-7-F")
DSIG("PWR_BTN", "BUCK_EN", "PWR")
DSIG("PWR_HOLD", "BUCK_EN", "PWR")
R("47k", "USB_5V", "USB_ON", "PWR"); DSIG("USB_ON", "BUCK_EN", "PWR")
R("100k", "PWR_BTN", "PWR_BTN_SNS", "PWR"); R("150k", "PWR_BTN_SNS", GND, "PWR")
P("SW1", "Switch:SW_Push", "POWER", "Button_Switch_SMD:SW_SPST_B3U-1000P", {1: "PWR_BTN_A", 2: "PWR_BTN"}, "B3U-1000P", "Omron", 0.45,
  blk="PWR", desc="on-board power button (bench); product button wires to J6")
TP(V33, "PWR"); TP("VLOGIC", "PWR")

# ------------------------------------------------------------------ 6 MCU
ESP = {"EN": 3, "IO0": 27, "IO1": 39, "IO2": 38, "IO3": 15, "IO4": 4, "IO5": 5, "IO6": 6, "IO7": 7, "IO8": 12, "IO9": 17, "IO10": 18,
       "IO11": 19, "IO12": 20, "IO13": 21, "IO14": 22, "IO15": 8, "IO16": 9, "3V3": 2, "TXD0": 37, "RXD0": 36, "IO17": 10, "IO18": 11,
       "USB_D-": 13, "USB_D+": 14, "IO21": 23, "IO35": 28, "IO36": 29, "IO37": 30, "IO38": 31, "IO39": 32, "IO40": 33, "IO41": 34,
       "IO42": 35, "IO45": 26, "IO46": 16, "IO47": 24, "IO48": 25}
GPIO = {
    "EN": "ESP_EN", "3V3": V33, "IO0": "BOOT_PAIR",
    "IO1": "VBAT_SNS", "IO2": "I_MOTOR", "IO4": "MOT_A_SNS", "IO5": "MOT_B_SNS", "IO7": "NTC_BOARD", "IO8": "NTC_MOTOR", "IO9": "PACK_TH",
    "IO11": "DRV_IN1", "IO12": "DRV_IN2", "IO13": "DRV_EN", "IO14": "DRV_nFAULT", "IO15": "STOP_SENSE", "IO16": "ILIM_PWM",
    "IO17": "ENC_SDA_A", "IO18": "ENC_SCL_B", "IO38": "ENC_CSN_Z", "IO39": "LAMP_L",
    "USB_D-": "USB_DN", "USB_D+": "USB_DP",
    "IO21": "CHOP_ACTIVE", "IO47": "CHOP_OK_MCU",
    "IO35": "LED_R", "IO36": "LED_G", "IO37": "LED_B",
    "IO41": "PWR_HOLD", "IO42": "PWR_BTN_SNS", "IO48": "BUZZ",
    "IO6": "PM_SDA", "IO10": "PM_SCL", "IO40": "BTN_R", "IO3": "HEATER", "IO45": "AFE_BOOT", "IO46": "BTN_L",
    "TXD0": "LAMP_P", "RXD0": "LAMP_R",
}
pins = {ESP[k]: v for k, v in GPIO.items()}
pins.update({1: GND, 40: GND, 41: GND})
P("U5", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N8", "RF_Module:ESP32-S3-WROOM-1", pins, "ESP32-S3-WROOM-1-N8", "Espressif", 3.30,
  blk="MCU", desc="Wi-Fi/BLE module, PCB antenna, 8 MB flash (WROOM-1U fits the same pads)")
C("22u", V33, GND, "MCU"); C("100n", V33, GND, "MCU")
R("10k", V33, "ESP_EN", "MCU"); C("1u", "ESP_EN", GND, "MCU")
P("SW2", "Switch:SW_Push", "RESET", "Button_Switch_SMD:SW_SPST_B3U-1000P", {1: "ESP_EN", 2: GND}, "B3U-1000P", "Omron", 0.45, blk="MCU",
  desc="reset (service)")
P("SW3", "Switch:SW_Push", "BOOT/PAIR", "Button_Switch_SMD:SW_SPST_B3U-1000P", {1: "BOOT_PAIR", 2: GND}, "B3U-1000P", "Omron", 0.45, blk="MCU",
  desc="boot at power-up, pair button in use; product button wires to J6")
for col, mpn, rv in (("R", "150060RS75000", "1k"), ("G", "150060GS75000", "470"), ("B", "150060BS75000", "470")):
    r = _ref("D")
    P(r, "Device:LED", {"R": "red", "G": "green", "B": "blue"}[col], "LED0603", {2: V33, 1: f"LED_{col}_K"}, mpn, "Wurth", 0.12, blk="MCU",
      desc="status LED 0603 (needs a light pipe or the external LED on J6)")
    R(rv, f"LED_{col}_K", f"LED_{col}", "MCU")
    R("330", f"LED_{col}", f"LED_{col}_EXT", "MCU", desc="to external LED on J6")
_cnt["Q"] = 10
NFET("BUZZ", "BUZZ_OD", GND, "MCU")
R("100k", "BUZZ", GND, "MCU")

# ------------------------------------------------------------------ 7 encoder
P("U6", "Sensor_Magnetic:MT6701QT", "MT6701QT", "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm",
  {14: "ENC_MODE", 13: V33, 16: GND, 17: GND, 6: "ENC_SDA_A", 7: "ENC_SCL_B", 8: "ENC_CSN_Z", 15: "ENC_OUT"},
  "MT6701QT-STD", "MagnTek", 0.90, blk="ENC", desc="14-bit magnetic angle sensor, QFN 3x3x0.75, bottom side on the shaft axis")
C("100n", V33, GND, "ENC"); C("1u", V33, GND, "ENC")
R("10k", V33, "ENC_MODE", "ENC", desc="fitted: I2C/SSI on pins 6-8")
R("10k", "ENC_MODE", GND, "ENC", dnp=True, desc="fit instead for ABZ on pins 6-8")
R("4.7k", V33, "ENC_SDA_A", "ENC"); R("4.7k", V33, "ENC_SCL_B", "ENC"); R("10k", V33, "ENC_CSN_Z", "ENC")

# ------------------------------------------------------------------ 8 USB, UI, expansion
P("J9", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
  {"S1": GND, "A1": GND, "A12": GND, "B1": GND, "B12": GND, "A4": "USB_5V", "A9": "USB_5V", "B4": "USB_5V", "B9": "USB_5V",
   "A5": "USB_CC1", "B5": "USB_CC2", "A7": "USB_DN", "B7": "USB_DN", "A6": "USB_DP", "B6": "USB_DP"},
  "USB4105-GF-A", "GCT", 0.75, blk="IO", desc="USB-C 2.0 receptacle, service port")
R("5.1k", "USB_CC1", GND, "IO"); R("5.1k", "USB_CC2", GND, "IO")
P("U7", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "SOT236", {1: "USB_DN", 6: "USB_DN", 3: "USB_DP", 4: "USB_DP", 5: "USB_5V", 2: GND},
  "USBLC6-2SC6", "STMicroelectronics", 0.25, blk="IO", desc="USB ESD protection")
C("1u", "USB_5V", GND, "IO")
P("J6", "Connector_Generic:Conn_02x06_Odd_Even", "USER I/O", "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical",
  {1: V33, 2: GND, 3: "PWR_BTN_A", 4: "PWR_BTN", 5: "STOP_A", 6: "DRV_nSLEEP", 7: "LED_R_EXT", 8: "LED_G_EXT", 9: "LED_B_EXT",
   10: "BUZZ_OD", 11: "BOOT_PAIR", 12: GND},
  "", "", 0.0, blk="IO", desc="wire pads to lid: power button 3-4, stop switch (normally closed) 5-6, RGB LED 7-9 to 3V3, buzzer 10, pair button 11-12")
ESD("STOP_A", "IO"); ESD("DRV_nSLEEP", "IO"); ESD("BOOT_PAIR", "IO")
TP("ESP_EN", "IO"); TP("ENC_OUT", "IO")
# rev B: head panel buttons Left / Right (Power stays on J6 3-4) and a lamp output for each lighted button
P("J7", "Connector_Generic:Conn_02x03_Odd_Even", "BUTTONS/LAMPS", "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical",
  {1: V33, 2: "BTN_L_A", 3: "BTN_R_A", 4: "LAMP_L_OD", 5: "LAMP_R_OD", 6: "LAMP_P_OD"}, "", "", 0.0, blk="IO",
  desc="wire pads to lid: Left button 1-2, Right button 1-3 (switch to 3V3); lamp returns 4 Left, 5 Right, 6 Power (open drain, lamp + to 3V3 or an external supply up to 30 V)")
for b in ("L", "R"):
    R("1k", f"BTN_{b}_A", f"BTN_{b}", "IO", desc="button input, active high"); R("10k", f"BTN_{b}", GND, "IO"); C("100n", f"BTN_{b}", GND, "IO"); ESD(f"BTN_{b}_A", "IO")
for b in ("L", "R", "P"):
    NFET(f"LAMP_{b}", f"LAMP_{b}_K", GND, "IO"); R("100k", f"LAMP_{b}", GND, "IO"); R("100", f"LAMP_{b}_K", f"LAMP_{b}_OD", "IO", desc="lamp current limit / protection")

# ------------------------------------------------------------------ 9 pack charger (rev B)
# U8 pin map and RRV0036A land pattern taken from TI datasheet SLUSEN5A (August 2026): 5 x 6 mm, pins 1-10 on the long left side,
# exposed pad 3.6 x 4.6 mm. Values follow the datasheet's solar typical application (figure 7-1) scaled to 2 A.
VCHG, CHG_SYS = "VCHG", "CHG_SYS"
FP["WIRE18"] = "CowEye:WirePad_18AWG"
P("J10", "Connector_Generic:Conn_01x01", "CHG+", "WIRE18", {1: "CHG_IN"}, blk="CHG", desc="solder pad, 18 AWG lead from the M12 charge socket, 10-32 V DC")
P("J11", "Connector_Generic:Conn_01x01", "CHG-", "WIRE18", {1: GND}, blk="CHG", desc="solder pad, 18 AWG lead from the M12 charge socket, return")
P("F3", "Device:Fuse", "5A", "Fuse:Fuse_Littelfuse-NANO2-451_453", {1: "CHG_IN", 2: "CHG_F"}, "0453005.MR", "Littelfuse", 1.31, blk="CHG",
  desc="SMD fuse 5 A 125 V fast, NANO2 453 series, on the charge input")
P("D201", "Device:D_TVS", "SMBJ33A", "Diode_SMD:D_SMB", {1: "CHG_SYS", 2: GND}, "SMBJ33A", "Littelfuse", 0.20, blk="CHG", desc="TVS 33 V standoff 600 W on the charger input bus, after the series diode")
P("D202", "Device:D_Schottky", "SK56", "SMC", {1: VCHG, 2: "CHG_F"}, "SK56", "SMC Diode Solutions", 0.28, blk="CHG",
  desc="series Schottky 5 A 60 V SMC: reverse-polarity protection and stops back-feed into the panel")
P("U8", "CowEye:BQ25756", "BQ25756", "Package_DFN_QFN:QFN-36-1EP_5x6mm_P0.5mm_EP3.6x4.6mm",
  {1: "PM_SCL", 2: "PM_SDA", 7: GND, 8: "PACK_TH_RAW", 9: "CHG_ICHG", 10: "CHG_ILIM",
   11: "CHG_FBG", 12: "CHG_FB", 13: "CHG_SRN", 14: "CHG_SRPF", 17: GND, 18: "CHG_SW2", 19: "CHG_HG2", 20: "CHG_BT2", 21: "CHG_LG2", 22: GND,
   23: "CHG_REGN", 24: "CHG_REGN", 25: "CHG_LG1", 26: "CHG_BT1", 27: "CHG_HG1", 28: "CHG_SW1", 29: "CHG_ACN", 30: "CHG_ACP",
   32: VCHG, 33: VCHG, 34: "CHG_ACUV", 35: "CHG_ACOV", 36: "CHG_FSW", 37: GND},
  "BQ25756RRVR", "Texas Instruments", 5.39, blk="CHG", desc="buck-boost charge controller, 4.2-70 V, MPPT, VQFN-36 (RRV)")
CFET = dict(mpn="BUK9M11-40HX", mfr="Nexperia", price=0.40, desc="N-FET 40 V 11 mOhm logic level, LFPAK33")
def CHGFET(ref, g, d, s):
    P(ref, "Transistor_FET:CSD18540Q5B", "BUK9M11-40H", "Package_TO_SOT_SMD:LFPAK33", {4: g, 5: d, 1: s, 2: s, 3: s}, blk="CHG", **CFET)
CHGFET("Q20", "CHG_HG1", CHG_SYS, "CHG_SW1")      # buck high side
CHGFET("Q21", "CHG_LG1", "CHG_SW1", GND)          # buck low side
CHGFET("Q22", "CHG_LG2", "CHG_SW2", GND)          # boost low side
CHGFET("Q23", "CHG_HG2", "CHG_SRP", "CHG_SW2")    # boost high side
P("L2", "Device:L", "4.7u", "Inductor_SMD:L_Bourns_SRP5030T", {1: "CHG_SW1", 2: "CHG_SW2"}, "SRP5030T-4R7M", "Bourns", 0.68, blk="CHG",
  desc="4.7 uH shielded, Isat 6 A, 53 mOhm, 2.8 mm tall (underside)")
P("R201", "Device:R", "5m", "R1206", {1: VCHG, 2: CHG_SYS}, "CSRF1206FT5L00", "Stackpole", 0.26, blk="CHG", desc="input current sense 5 mOhm 1 % 1 W 1206 (any equivalent metal current-sense resistor)")
P("R202", "Device:R", "5m", "R1206", {1: "CHG_SRP", 2: VBUS}, "CSRF1206FT5L00", "Stackpole", 0.26, blk="CHG", desc="charge current sense 5 mOhm 1 % 1 W 1206 (any equivalent metal current-sense resistor)")
for _ in range(3): C("4.7u/100V", CHG_SYS, GND, "CHG")
for _ in range(2): C("4.7u/100V", "CHG_SRP", GND, "CHG")
C("4.7u/100V", VCHG, GND, "CHG"); C("100n/100V", VCHG, GND, "CHG"); C("100n/100V", CHG_SYS, GND, "CHG"); C("100n/100V", "CHG_SRP", GND, "CHG")
# sense filters as in the datasheet: 10 ohm in each sense line, 470 nF across, 100 nF to ground
R("10", VCHG, "CHG_ACP", "CHG"); R("10", CHG_SYS, "CHG_ACN", "CHG"); C("470n", "CHG_ACP", "CHG_ACN", "CHG"); C("100n", "CHG_ACP", GND, "CHG"); C("100n", "CHG_ACN", GND, "CHG")
R("10", "CHG_SRP", "CHG_SRPF", "CHG"); R("10", VBUS, "CHG_SRN", "CHG"); C("470n", "CHG_SRPF", "CHG_SRN", "CHG"); C("100n", "CHG_SRPF", GND, "CHG"); C("100n", "CHG_SRN", GND, "CHG")
C("100n", "CHG_BT1", "CHG_SW1", "CHG"); C("100n", "CHG_BT2", "CHG_SW2", "CHG")
C("10u", "CHG_REGN", GND, "CHG")
R("249k", VBUS, "CHG_FB", "CHG", desc="charge voltage 20.2 V = 1.536 V x (1 + 249k/20.5k)")
R("20.5k", "CHG_FB", "CHG_FBG", "CHG", desc="returns to the FBG pin, which opens when there is no charge input, so the divider does not drain the pack")
R("24.9k", "CHG_ICHG", GND, "CHG", desc="charge current limit 2 A (50 A.kOhm / R)")
R("49.9k", "CHG_FSW", GND, "CHG", desc="500 kHz")
R("4.99k", "CHG_ILIM", GND, "CHG", desc="input current limit 4 A (20 A.kOhm / R with the 5 mOhm input sense resistor)")
R("1M", VCHG, "CHG_ACUV", "CHG", desc="input window: stops below 10.1 V, holds the source at 11.1 V or above, stops above 33.5 V")
R("82.5k", "CHG_ACUV", "CHG_ACOV", "CHG")
R("40.2k", "CHG_ACOV", GND, "CHG")
R("5.23k", "CHG_REGN", "PACK_TH_RAW", "CHG", desc="TS bias for a 10k (103AT-type) pack thermistor: no charge below 0 C")
R("30.1k", "PACK_TH_RAW", GND, "CHG")
# charge enable (pin 7) is tied straight to ground: the charger runs on its own; firmware stops charging with the EN_CHG bit over I2C
R("4.7k", V33, "PM_SDA", "CHG"); R("4.7k", V33, "PM_SCL", "CHG")
# STAT1, STAT2, PG and INT are left open: the same status is read over I2C
# wake the logic supply when charge power appears, so the ESP32 can turn on solar tracking
R("220k", VCHG, "CHG_ON", "CHG"); DZ("5V6", "CHG_ON", GND, "CHG", "BZT52C5V6-7-F"); DSIG("CHG_ON", "BUCK_EN", "CHG")
# heater output: fed from the charge input, never from the pack
P("J12", "Connector_Generic:Conn_01x02", "HEATER", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", {1: VCHG, 2: "HTR_N"}, blk="CHG",
  desc="pads for the optional dock heater film (5-10 W), switched low side")
P("Q24", "Transistor_FET:2N7002", "IRLML0060", "SOT23", {1: "HTR_G", 3: "HTR_N", 2: GND}, "IRLML0060TRPBF", "Infineon", 0.20, blk="CHG",
  desc="N-FET 60 V 2.7 A SOT-23, logic level, heater switch")
R("100", "HEATER", "HTR_G", "CHG"); R("100k", "HTR_G", GND, "CHG")

# ------------------------------------------------------------------ 10 cell monitor and balancer (rev B)
TAPS = ["BAT_N", "TAP_C1", "TAP_C2", "TAP_C3", "TAP_C4", "VBAT_P"]
VC = [f"AFE_VC{i}" for i in range(6)]
P("U9", "Battery_Management:BQ76920PW", "BQ7692006", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
  {3: GND, 4: "PM_SDA", 5: "PM_SCL", 6: "AFE_TS1", 7: "AFE_CAP1", 8: "AFE_REGOUT", 9: "AFE_BAT", 10: "AFE_BAT",
   12: VC[5], 13: VC[4], 14: VC[3], 15: VC[2], 16: VC[1], 17: VC[0], 18: GND, 19: GND, 20: "AFE_ALERT"},
  "BQ7692006PWR", "Texas Instruments", 2.98, blk="MON", desc="3-5 cell monitor with internal balancing, I2C address 0x18, 3.3 V regulator, no CRC")
for i in range(6):
    R("100", TAPS[i], VC[i], "MON", desc="tap filter and balance resistor (about 20 mA)")
for i in range(5):
    C("1u", VC[i + 1], VC[i], "MON")
C("1u", VC[0], GND, "MON")
R("1k", "VBAT_P", "AFE_BAT", "MON"); C("4.7u/100V", "AFE_BAT", GND, "MON")
C("4.7u", "AFE_REGOUT", GND, "MON"); C("1u", "AFE_CAP1", GND, "MON")
R("10k", "AFE_TS1", GND, "MON", desc="fixed resistor in place of a thermistor; pack temperature is read through the charger TS node")
DSIG("AFE_BOOT", "AFE_TS1", "MON"); R("100k", "AFE_BOOT", GND, "MON")
R("1M", "AFE_ALERT", GND, "MON"); TP("AFE_ALERT", "MON")

# power flags for ERC
FLAGS = [GND, V33, VBUS, "VLOGIC", "USB_5V", "VBAT_P", "BAT_N", "CHG_IN", "AFE_BAT"]


def nets():
    n = {}
    for p in parts:
        for pin, net in p["pins"].items():
            n.setdefault(net, []).append((p["ref"], pin))
    return n


if __name__ == "__main__":
    n = nets()
    refs = [p["ref"] for p in parts]
    assert len(refs) == len(set(refs)), [r for r in refs if refs.count(r) > 1]
    print(len(parts), "parts", len(n), "nets")
    for k, v in sorted(n.items()):
        if len(v) < 2:
            print("single-pin net:", k, v)
