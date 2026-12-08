#!/usr/bin/env python3
"""BOM with ratings and prices -> bom/bom.csv and bom/cost_analysis.md.

Price status per line:
  Q  = price seen in a distributor listing / search result on 2026-12-04 (source given)
  E  = ESTIMATE by the designer from typical distributor price levels for the part class; NOT a quote
Every E price must be replaced by a real quote before a build decision (design_risks R-10).
Run: python3 scripts/cost_calcs.py
"""
import csv, os, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOM = os.path.join(ROOT, 'bom')
DATE = '2026-12-04'
VERIFY = 'verify (datasheet not obtained, see datasheets/README.md)'

# refs, qty, value, manufacturer, MPN, description, package/footprint, V rating, I rating, P rating, isolation, temp,
# price q1, q100, q1000, status, price source, datasheet, availability / sourcing note, alternate
L = [
 ('PS1,PS2', 2, 'LOP-300-24', 'MEAN WELL', 'LOP-300-24', 'AC/DC open frame 24 V; 180 W convection / 300 W with 10.98 CFM',
  'open frame 101.6x50.8x25.4 mm, JST VH', 'in 80-264 VAC', 'out 7.5 A conv. / 12.5 A fan / 12.5 A peak 3 s', '180 W conv. / 300 W fan',
  'I/P-O/P 4 kVac (2xMOPP), I/P-FG 2 kVac, O/P-FG 1.5 kVac', '-40..+80 C (derating)', 42.40, 37.50, 34.00, 'Q/Q/E',
  'Jameco/Bravo listing $42.40 (1), $37.50 (20+); Newark $48.81; 1000-pc is E', 'meanwell.com LOP-300-SPEC (2026-09-02)',
  'Multi-distributor stock; single manufacturer', 'Mean Well LOP-200-24 (same outline, 141.6 W conv.: less margin); TDK-Lambda CUS200M-24 (different outline)'),
 ('U1,U2', 2, 'TPS26631PWPR', 'Texas Instruments', 'TPS26631PWPR', 'eFuse 4.5-60 V, 0.6-6 A, OVP cut-off, 2x pulse current',
  'HTSSOP-20 PowerPAD', '60 V', '6 A', '-', 'none (SELV)', 'TJ -40..+125 C', 3.60, 2.60, 1.90, 'E/E/Q',
  'search: $1.40-2.40 at 1k; 1 and 100 pc are E', 'ti.com tps2663.pdf', 'Single source (TI)', 'TPS26630 (1x current limit; check package availability)'),
 ('Q1,Q3', 2, 'CSD19537Q3', 'Texas Instruments', 'CSD19537Q3', 'N-MOSFET 100 V, reverse-current blocking', 'VSON-8 3.3x3.3',
  '100 V', 'see datasheet', '-', '-', '-55..+150 C', 1.20, 0.80, 0.55, 'E', 'designer estimate', 'ti.com CSD19537Q3 (SLPS549B)',
  'Single source (TI)', 'any 60-100 V N-MOSFET <= 15 mOhm in SON 3.3x3.3 with the same pinout (verify)'),
 ('Q2,Q4', 2, 'BSS138', 'onsemi', 'BSS138', 'N-MOSFET 50 V gate pull-down', 'SOT-23', '50 V', '0.22 A', '0.36 W', '-', '-55..+150 C',
  0.15, 0.06, 0.03, 'E', 'designer estimate', 'onsemi BSS138', 'Multi-source (Nexperia, Diodes Inc.)', 'Nexperia BSS138'),
 ('L1,L2', 2, '2.2u', 'Coilcraft', 'XAL1010-222MED', 'Power inductor 2.2 uH, DCR 2.8 mOhm max, Isat 34 A', '10x10 mm SMD',
  '-', 'Isat 34 A', '-', '-', VERIFY, 3.50, 2.60, 2.00, 'E', 'designer estimate', 'coilcraft.com XAL1010 (download blocked)',
  'Single source (Coilcraft)', 'Bourns SRP1245A series 2.2 uH (verify Isat/DCR; needs new footprint)'),
 ('C4,C9', 2, '470u 50V', 'Panasonic', 'EEU-FR1H471', 'Aluminium electrolytic, low ESR, 105 C 10 000 h', 'radial 12.5x20, LS 5',
  '50 V', 'see datasheet', '-', '-', '-40..+105 C', 0.90, 0.55, 0.40, 'E', 'designer estimate', 'industrial.panasonic.com FR series',
  'Multi-distributor', 'Nichicon / Rubycon 470 uF 50 V 105 C low-ESR 12.5 mm (verify ESR, ripple)'),
 ('D2,D5', 2, 'SMCJ30A', 'Littelfuse', 'SMCJ30A', 'TVS unidirectional, VRWM 30 V, 1500 W 10/1000 us', 'DO-214AB (SMC)', 'VRWM 30 V',
  '-', '1500 W peak', '-', VERIFY, 0.45, 0.25, 0.15, 'E', 'designer estimate', 'littelfuse.com SMCJ (download blocked)',
  'Multi-source JEDEC part', 'Bourns / Vishay SMCJ30A'),
 ('C2,C5,C6,C7,C10,C11', 6, '1u 100V X7R', 'Murata', 'GRM31CR72A105KA01L', 'MLCC 1 uF 100 V X7R', '1206', '100 V', '-', '-', '-',
  '-55..+125 C', 0.25, 0.10, 0.05, 'E', 'designer estimate', 'murata.com', 'Multi-source', 'any 1 uF 100 V X7R 1206'),
 ('C3,C8', 2, '33n 50V', 'Murata', 'GRM188R71H333KA61D', 'MLCC 33 nF 50 V X7R (dVdT)', '0603', '50 V', '-', '-', '-', '-55..+125 C',
  0.10, 0.02, 0.01, 'E', 'designer estimate', 'murata.com', 'Multi-source', 'any 33 nF 50 V X7R 0603'),
 ('R1,R11', 2, '432k', 'YAGEO', 'RC0603FR-07432KL', 'Resistor 1 % 0603', '0603', '75 V', '-', '0.1 W', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 1 % 0603'),
 ('R2,R12', 2, '8.87k', 'YAGEO', 'RC0603FR-078K87L', 'Resistor 1 % 0603', '0603', '75 V', '-', '0.1 W', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 1 % 0603'),
 ('R3,R13', 2, '20k', 'YAGEO', 'RC0603FR-0720KL', 'Resistor 1 % 0603', '0603', '75 V', '-', '0.1 W', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 1 % 0603'),
 ('R4,R14', 2, '3k', 'YAGEO', 'RC0603FR-073KL', 'Resistor 1 % 0603 (ILIM)', '0603', '75 V', '-', '0.1 W', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 1 % 0603'),
 ('R5,R15', 2, '499k', 'YAGEO', 'RC0603FR-07499KL', 'Resistor 1 % 0603', '0603', '75 V', '-', '0.1 W', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 1 % 0603'),
 ('R6,R16', 2, '56k', 'YAGEO', 'RC0603FR-0756KL', 'Resistor 1 % 0603', '0603', '75 V', '-', '0.1 W', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 1 % 0603'),
 ('R7,R8,R17,R18', 4, '4.7k', 'YAGEO', 'RC0603FR-074K7L', 'Resistor 1 % 0603 (LED)', '0603', '75 V', '-', '0.1 W', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 1 % 0603'),
 ('R9,R19', 2, '0', 'YAGEO', 'RC0603JR-070RL', 'Jumper 0603 (MODE = auto-retry)', '0603', '-', '1 A', '-', '-', '-55..+155 C', 0.10, 0.01, 0.004, 'E', 'designer estimate', 'yageo.com RC series', 'Multi-source', 'any 0 ohm 0603'),
 ('D1,D4', 2, 'RED', 'Lite-On', 'LTST-C191KRKT', 'LED red 0603 (fault)', '0603', '5 V rev.', '30 mA', '-', '-', '-40..+85 C', 0.25, 0.08, 0.04, 'E', 'designer estimate', 'optoelectronics.liteon.com', 'Multi-source', 'any red 0603 LED'),
 ('D3,D6', 2, 'GREEN', 'Lite-On', 'LTST-C191KGKT', 'LED green 0603 (output on)', '0603', '5 V rev.', '30 mA', '-', '-', '-40..+85 C', 0.25, 0.08, 0.04, 'E', 'designer estimate', 'optoelectronics.liteon.com', 'Multi-source', 'any green 0603 LED'),
 ('J1', 1, 'AC IN L/N/PE', 'WAGO', '236-203', 'PCB terminal block 3-pole, 7.5 mm, 2.5 mm2, lever-free push-in (operating tool)', 'THT 7.5 mm',
  VERIFY, '24 A', '-', VERIFY, VERIFY, 2.80, 2.20, 1.80, 'E', 'designer estimate', 'wago.com 236-203 (not obtained)', 'Single source (WAGO)', 'Phoenix Contact MKDS 5/3-7,62 (1704936; needs a custom footprint)'),
 ('F1', 1, 'T6.3A', 'Littelfuse', '021506.3MXP', 'Fuse 5x20 mm ceramic, time-lag, 6.3 A 250 VAC, 1500 A breaking', '5x20 mm cartridge',
  '250 VAC', '6.3 A', '-', '-', VERIFY, 0.80, 0.45, 0.30, 'E', 'designer estimate', 'littelfuse.com 215 series (download blocked)', 'Multi-source (Schurter SPT, Bel 5HT)', 'SCHURTER SPT 5x20 T6.3A (verify breaking capacity >= 1500 A)'),
 ('F1 holder', 1, 'FAB', 'SCHURTER', '0031.3551', 'Fuse holder 5x20 shock-safe, PCB', 'THT', '250 VAC', '10 A (VDE), 12 A (UL)', '2.5 W at 10 A',
  'OVC III, PD3 (IEC 60664-1)', '-40..+85 C', 2.50, 1.80, 1.40, 'E', 'designer estimate', 'schurter.com FAB (in datasheets/)', 'Single source', 'Littelfuse 01000056Z-type holders (needs new footprint)'),
 ('RV1', 1, 'TMOV 275VAC', 'Littelfuse', 'TMOV14RP275E', 'Thermally protected MOV 14 mm, 275 VAC', 'radial, 7.5 mm', '275 VAC', VERIFY, VERIFY, '-', VERIFY,
  1.60, 1.00, 0.70, 'E', 'designer estimate', 'littelfuse.com TMOV (download blocked)', 'Single source', 'Bourns / Epcos thermally protected MOV 275 VAC (needs footprint check)'),
 ('C1', 1, '100n X2', 'KEMET', 'R463F310040M1M', 'Film capacitor X2 0.1 uF 310 VAC', 'THT 13x5 mm, 10 mm', '310 VAC', '-', '-', 'X2 (IEC 60384-14)', VERIFY,
  0.60, 0.35, 0.22, 'E', 'designer estimate', 'kemet.com R46 (not obtained)', 'One R46 listing shows discontinued: check status', 'any X2 MKP 0.1 uF 310 VAC 10 mm pitch, IEC 60384-14 approved'),
 ('J2,J3', 2, 'B2P3-VH', 'JST', 'B2P3-VH', 'Header VH 2 contacts in 3-way pitch (AC to module CN1)', 'THT 7.92 mm', '250 V', '10 A', '-', '-', '-25..+85 C',
  0.30, 0.18, 0.12, 'E', 'designer estimate', 'jst-mfg.com VH', 'Single source (JST); clones exist', 'JST B3P-VH with middle pin removed'),
 ('J4,J6', 2, 'B6P-VH', 'JST', 'B6P-VH', 'Header VH 6-way (module CN2 to carrier)', 'THT 3.96 mm', '250 V', '10 A per contact', '-', '-', '-25..+85 C',
  0.45, 0.30, 0.20, 'E', 'designer estimate', 'jst-mfg.com VH', 'Single source (JST); clones exist', '-'),
 ('J5,J7', 2, 'OUT +24V/COM', 'Phoenix Contact', '1715721', 'PCB screw terminal MKDS 1,5/ 2-5,08', 'THT 5.08 mm', VERIFY, VERIFY, '-', '-', VERIFY,
  1.20, 0.85, 0.65, 'E', 'designer estimate', 'phoenixcontact.com 1715721 (download blocked)', 'Multi-source style', 'pin-compatible 5.08 mm 2-pole terminal rated >= 10 A'),
 ('harness AC', 4, 'VHR-3N', 'JST', 'VHR-3N', 'Housing 3-way VH (2 per AC harness, 2 harnesses)', '-', '250 V', '10 A', '-', '-', '-25..+85 C', 0.15, 0.08, 0.05, 'E', 'designer estimate', 'jst-mfg.com VH', 'Single source', '-'),
 ('harness DC', 4, 'VHR-6N', 'JST', 'VHR-6N', 'Housing 6-way VH (2 per DC harness, 2 harnesses)', '-', '250 V', '10 A', '-', '-', '-25..+85 C', 0.20, 0.12, 0.08, 'E', 'designer estimate', 'jst-mfg.com VH', 'Single source', '-'),
 ('harness terminals', 32, 'SVH-21T-P1.1', 'JST', 'SVH-21T-P1.1', 'Crimp contact VH, 18-22 AWG', '-', '250 V', '10 A', '-', '-', '-25..+85 C', 0.10, 0.04, 0.02, 'E', 'designer estimate', 'jst-mfg.com VH', 'Single source', '-'),
 ('harness wire', 3, '18 AWG (m)', 'any', 'UL 1015 18 AWG', 'Hook-up wire 600 V (mains harness) / UL 1007 300 V allowed for DC', '-', '600 V', '-', '-', '-', '105 C',
  0.40, 0.25, 0.18, 'E', 'designer estimate', '-', 'Commodity', '-'),
 ('standoffs metal', 6, 'M3x10 hex', 'TBD', 'TBD', 'M3 x 10 mm hex standoff, brass/steel, dia <= 6 mm (module FG bond)', '-', '-', '-', '-', '-', '-', 0.30, 0.15, 0.08, 'E', 'designer estimate', '-', 'Commodity (part number to be selected)', '-'),
 ('standoffs nylon', 2, 'M3x10 nylon', 'TBD', 'TBD', 'M3 x 10 mm nylon standoff (module bottom-left hole, insulated)', '-', '-', '-', '-', '-', '-', 0.20, 0.10, 0.05, 'E', 'designer estimate', '-', 'Commodity (part number to be selected)', '-'),
 ('screws/washers', 16, 'M3 set', 'TBD', 'TBD', 'M3 screws, serrated/star washers on FG and H1', '-', '-', '-', '-', '-', '-', 0.05, 0.03, 0.02, 'E', 'designer estimate', '-', 'Commodity', '-'),
 ('PCB', 1, 'EPS-24DC v2', 'fab TBD', '-', 'PCB 205 x 180 mm, 2 layers, 2 oz outer, FR-4 1.6 mm, HASL LF, routed isolation slots', '-', '-', '-', '-', '-', '-',
  19.00, 8.80, 5.20, 'E', 'designer estimate (proto price per board in a 5-pc order)', '-', 'Many fabs', '-'),
]
# ---- v2: channel monitors (refs 1xx / 2xx) and isolated network/logic domain (refs 3xx). All prices are E (designer estimates).
def _e(refs, value, mfr, mpn, descr, pkg, v, i, iso, p1, p100, p1k, src, alt='-', ds='-'):
    return (refs, len(refs.split(',')), value, mfr, mpn, descr, pkg, v, i, '-', iso, '-40..+85 C', p1, p100, p1k, 'E', 'designer estimate', ds, src, alt)
V2 = [
 _e('PS101,PS201', 'ITQ2405SA-H', 'XP Power', 'ITQ2405SA-H', 'Isolated DC/DC 6 W, 9-36 V in, 5 V 1.2 A out (logic supply)', 'SIP-7', '36 V in', '1.2 A', '3000 VDC (-H)', 9.50, 7.80, 6.50, 'Single source (XP Power)', 'Recom R05-type 3 kV SIP (new footprint)', 'xppower.com ITQ'),
 _e('U103,U203', 'ISO1644DWR', 'Texas Instruments', 'ISO1644DWR', 'I2C isolator + 3 GPIO, 5 kVrms, default-low outputs', 'SOIC-16W', '5.5 V', '-', '5000 Vrms reinforced', 4.20, 3.10, 2.40, 'Single source (TI)', 'ADuM1250 + separate GPIO isolator (different footprint)', 'ti.com iso1644.pdf'),
 _e('U102,U202', 'ADS1115IDGSR', 'Texas Instruments', 'ADS1115IDGSR', '16-bit 4-ch I2C ADC', 'VSSOP-10', '5.5 V', '-', '-', 4.80, 3.30, 2.40, 'Single source (TI); widely stocked', '-', 'ti.com ads1115.pdf'),
 _e('U101,U201', 'LM2936MP-3.3', 'Texas Instruments', 'LM2936MP-3.3/NOPB', 'LDO 40 V 50 mA 3.3 V (channel side)', 'SOT-223', '40 V', '50 mA', '-', 1.30, 0.85, 0.60, 'Single source (TI)', '-', 'ti.com lm2936.pdf'),
 _e('U301', 'AP7361C-33E', 'Diodes Inc.', 'AP7361C-33E-13', 'LDO 1 A 3.3 V (logic)', 'SOT-223', '6 V', '1 A', '-', 0.50, 0.30, 0.20, 'Multi-source class', '-', 'diodes.com AP7361C'),
 _e('U302', 'STM32G0B1CBT6', 'STMicroelectronics', 'STM32G0B1CBT6', 'MCU Cortex-M0+ 64 MHz, 128 KB flash', 'LQFP-48', '3.6 V', '-', '-', 3.60, 2.60, 1.90, 'Single source (ST)', 'STM32G0B1CBT6N / G071CBT6 (less RAM)', 'st.com'),
 _e('U304', 'W5500', 'WIZnet', 'W5500', 'Hardwired TCP/IP Ethernet controller with PHY', 'LQFP-48', '3.6 V', '-', '-', 3.90, 3.00, 2.40, 'Single source (WIZnet)', '-', 'wiznet.io W5500 datasheet'),
 _e('U303', '24AA02E48', 'Microchip', '24AA02E48T-I/OT', 'I2C EEPROM with factory EUI-48 MAC', 'SOT-23-5', '5.5 V', '-', '-', 0.40, 0.30, 0.25, 'Single source (Microchip)', '-', 'microchip.com 24AA02E48'),
 _e('J303', 'HR911105A', 'HanRun', 'HR911105A', 'RJ45 with integrated magnetics and LEDs', 'THT', '-', '-', '1500 Vrms (magnetics)', 1.80, 1.10, 0.80, 'Multi-source clones', 'Bel MagJack 08B0-1X1T-36-F (verify footprint)', 'hanrun HR911105A'),
 _e('Y301', '25MHz', 'Abracon', 'ABLS-25.000MHZ-B4-T', 'Crystal 25 MHz 18 pF', 'HC49-SD', '-', '-', '-', 0.45, 0.28, 0.20, 'Multi-source', 'any 25 MHz HC49-SD 18 pF, ESR <= 40 ohm', 'abracon.com'),
 _e('J301', 'SWD', 'Samtec', 'FTSH-105-01-L-DV-K', 'Header 2x5 1.27 mm (Cortex debug)', 'SMD', '-', '-', '-', 2.20, 1.40, 1.00, 'Single source', 'any 2x5 1.27 mm (may be unpopulated in production)', '-'),
 _e('J302', 'UART', 'Amphenol', '77311-118-03LF', 'Header 1x3 2.54 mm', 'THT', '-', '-', '-', 0.20, 0.10, 0.06, 'Commodity', '-', '-'),
 _e('SW301', 'TL3342', 'E-Switch', 'TL3342F160QG', 'Tactile switch (factory reset)', 'SMD', '12 V', '50 mA', '-', 0.30, 0.18, 0.12, 'Multi-source', '-', '-'),
 _e('F101,F201', '0.5A 63V', 'Littelfuse', '0466.500NR', 'Fuse 0.5 A fast 63 V (auxiliary supply)', '1206', '63 V', '0.5 A', '-', 0.40, 0.22, 0.15, 'Multi-source class', '-', 'littelfuse.com 466'),
 _e('D101,D201', 'SS14', 'onsemi', 'SS14', 'Schottky 1 A 40 V (5 V OR)', 'SMA', '40 V', '1 A', '-', 0.15, 0.06, 0.03, 'Multi-source', '-', '-'),
 _e('D102,D202', 'BAT54WS', 'Nexperia', 'BAT54WS', 'Schottky 30 V (FLT sense)', 'SOD-323', '30 V', '0.2 A', '-', 0.10, 0.04, 0.02, 'Multi-source', '-', '-'),
 _e('Q101,Q201', 'BSS138', 'onsemi', 'BSS138', 'N-MOSFET (SHDN pull-down)', 'SOT-23', '50 V', '0.22 A', '-', 0.15, 0.06, 0.03, 'Multi-source', '-', '-'),
 _e('D301,D302', 'LED G/Y', 'Lite-On', 'LTST-C191KGKT / KSKT', 'LED 0603 green (RUN), yellow (MODBUS)', '0603', '-', '30 mA', '-', 0.25, 0.08, 0.04, 'Multi-source', '-', '-'),
 _e('TH101,TH201', '10k NTC', 'Murata', 'NCP18XH103F03RB', 'NTC 10 k B3380', '0603', '-', '-', '-', 0.20, 0.08, 0.05, 'Multi-source', '-', '-'),
 _e('C101,C201', '10u 50V X7R', 'Murata', 'GRM32ER71H106KA12L', 'MLCC 10 uF 50 V X7R', '1210', '50 V', '-', '-', 0.60, 0.30, 0.20, 'Multi-source', '-', '-'),
 _e('C104,C204', '10u 16V Ta', 'KEMET', 'T491A106K016AT', 'Tantalum 10 uF 16 V (LDO stability)', 'EIA-3216', '16 V', '-', '-', 0.35, 0.18, 0.12, 'Multi-source', '-', '-'),
 _e('C103,C203', '1u 100V X7R', 'Murata', 'GRM31CR72A105KA01L', 'MLCC 1 uF 100 V X7R', '1206', '100 V', '-', '-', 0.25, 0.10, 0.05, 'Multi-source', '-', '-'),
 _e('C326', '1n 2kV', 'KEMET', 'C1808C102KGRACTU', 'MLCC 1 nF 2 kV (RJ45 shield)', '1808', '2 kV', '-', '-', 0.60, 0.35, 0.25, 'Multi-source', '-', '-'),
 _e('C102,C202,C302,C315,C316', '10u 10V', 'Murata', 'GRM21BR61A106KE19L', 'MLCC 10 uF 10 V', '0805', '10 V', '-', '-', 0.15, 0.05, 0.03, 'Multi-source', '-', '-'),
 _e('C301', '22u 10V', 'Murata', 'GRM31CR61A226KE19L', 'MLCC 22 uF 10 V', '1206', '10 V', '-', '-', 0.30, 0.12, 0.08, 'Multi-source', '-', '-'),
 _e('C305,C318', '4.7u', 'Murata', 'GRM188R61A475KE15D', 'MLCC 4.7 uF 10 V', '0603', '10 V', '-', '-', 0.10, 0.03, 0.02, 'Multi-source', '-', '-'),
 _e('C105,C106,C107,C109,C110,C205,C206,C207,C209,C210,C303,C304,C306,C307,C308,C309,C310,C311,C312,C313,C314,C317', '100n', 'Murata', 'GRM188R71H104KA93D', 'MLCC 100 nF 50 V X7R', '0603', '50 V', '-', '-', 0.10, 0.01, 0.005, 'Multi-source', '-', '-'),
 _e('C108,C208,C319,C325,C322,C323,C324,C320,C321', 'small MLCC', 'Murata', 'GRM188 series (10n/22n/6.8n X7R, 18p C0G)', 'MLCC 0603 small values (see schematic per ref)', '0603', '50 V', '-', '-', 0.10, 0.01, 0.005, 'Multi-source', '-', '-'),
 _e('L301', '120R@100M', 'Murata', 'BLM18PG121SN1D', 'Ferrite bead (3V3A)', '0603', '-', '2 A', '-', 0.10, 0.03, 0.02, 'Multi-source', '-', '-'),
 _e('R106,R206', '10k 0.1%', 'YAGEO', 'RT0603BRD0710KL', 'Resistor 0.1 % 0603 (IMON)', '0603', '75 V', '-', '-', 0.30, 0.10, 0.06, 'Multi-source', '-', '-'),
 _e('R101,R102,R201,R202,R103,R104,R203,R204,R105,R205,R107,R207,R108,R208,R109,R209,R110,R210,R111,R211,R112,R212,R113,R213,R301,R302,R303,R304,R305,R306,R307,R308,R309,R310,R311,R312', 'R 0603', 'YAGEO', 'RC0603FR-07 series', 'Resistors 1 % 0603 (values per schematic)', '0603', '75 V', '-', '-', 0.10, 0.01, 0.004, 'Multi-source', '-', 'yageo.com RC series'),
 _e('R313', '1M', 'YAGEO', 'RC1206FR-071ML', 'Resistor 1 M 1206 (shield bleed)', '1206', '200 V', '-', '-', 0.10, 0.01, 0.005, 'Multi-source', '-', '-'),
]
L = [r for r in L if r[0] != 'PCB'] + V2 + [r for r in L if r[0] == 'PCB']
HEAD = ['Refs', 'Qty', 'Value', 'Manufacturer', 'MPN', 'Description', 'Package', 'Voltage rating', 'Current rating', 'Power rating',
        'Isolation rating', 'Temperature rating', 'Unit price 1 (USD)', 'Unit price 100 (USD)', 'Unit price 1000 (USD)', 'Price status',
        'Price source', 'Datasheet', 'Availability / sourcing', 'Alternate']
with open(os.path.join(BOM, 'bom.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(HEAD)
    for r in L: w.writerow(r)

tot = [sum(r[1] * r[12 + k] for r in L) for k in range(3)]
mod = [sum(r[1] * r[12 + k] for r in L if r[4] == 'LOP-300-24') for k in range(3)]
pcb = [sum(r[1] * r[12 + k] for r in L if r[0] == 'PCB') for k in range(3)]
harness = [sum(r[1] * r[12 + k] for r in L if r[0].startswith('harness') or r[0].startswith('standoff') or r[0].startswith('screw')) for k in range(3)]
net2 = [sum(r[1] * r[12 + k] for r in V2) for k in range(3)]
rest = [tot[k] - mod[k] - pcb[k] - harness[k] - net2[k] for k in range(3)]
ASSY = [0.0, 18.0, 9.0]        # E: SMT + THT assembly per board (contract), prototype hand-built (labour not costed)
HARN = [0.0, 4.0, 2.0]         # E: harness crimping per board (2 AC + 2 DC harnesses)
TEST = [0.0, 5.0, 3.0]         # E: functional + hipot routine test per board
n_lines = len([r for r in L])
n_parts = sum(r[1] for r in L if not r[0].startswith(('harness', 'standoff', 'screw', 'PCB')))
uniq = len({r[4] for r in L if not r[0].startswith(('harness', 'standoff', 'screw', 'PCB'))})

def m(x): return '$%.2f' % x
md = f"""# Cost analysis

Generated by `scripts/cost_calcs.py`. Pricing date: **{DATE}**. Currency: USD, excluding tax, shipping and duty.

> Only the module prices (qty 1 and 20+) and the TPS26631 1k range come from distributor listings or search results.
> Every other price is a **designer estimate** (status E in `bom/bom.csv`) based on typical price levels for the part
> class. They are not quotes. Get real quotes before any build or pricing decision (design_risks R-10).

## Summary per board

| Block | 1 pc (prototype) | 100 pcs | 1 000 pcs |
|---|---|---|---|
| 2 × LOP-300-24 modules | {m(mod[0])} | {m(mod[1])} | {m(mod[2])} |
| Carrier electronics (eFuses, FETs, filters, connectors, fuse, MOV) | {m(rest[0])} | {m(rest[1])} | {m(rest[2])} |
| v2 monitoring + Ethernet/Modbus logic (isolated DC/DCs, isolators, ADCs, MCU, W5500, RJ45) | {m(net2[0])} | {m(net2[1])} | {m(net2[2])} |
| Harness parts, standoffs, screws | {m(harness[0])} | {m(harness[1])} | {m(harness[2])} |
| PCB 205 × 180 mm, 2 layers, 2 oz | {m(pcb[0])} | {m(pcb[1])} | {m(pcb[2])} |
| **BOM total** | **{m(tot[0])}** | **{m(tot[1])}** | **{m(tot[2])}** |
| PCB assembly (E) | hand-built | {m(ASSY[1])} | {m(ASSY[2])} |
| Harness crimping (E) | hand-built | {m(HARN[1])} | {m(HARN[2])} |
| Routine test incl. hipot (E) | — | {m(TEST[1])} | {m(TEST[2])} |
| **Built and tested** | **{m(tot[0])} + labour** | **{m(tot[1] + ASSY[1] + HARN[1] + TEST[1])}** | **{m(tot[2] + ASSY[2] + HARN[2] + TEST[2])}** |

The two modules are {100 * mod[1] / tot[1]:.0f} % of the 100-piece BOM. The carrier adds protection and filtering for about
{m(rest[1])} per board, which is the price of independent eFuse protection, OVP cut-off, reverse blocking and filtering on each channel.

Component count (excluding harness, hardware and PCB): **{n_parts} placed parts, {uniq} unique part numbers**, {n_lines} BOM lines in total.

## Prototype build (quantity 1-5)

* Buy 3 modules (one spare) and parts for 5 boards; order 5 PCBs (minimum order at most fabs).
* Hand assembly is practical: smallest parts are 0603 and the 0.65 mm-pitch HTSSOP / VSON (use stencil and hot air or a reflow oven; the exposed pads need paste).
* Budget for one board set: about {m(tot[0] * 1.15)} including a 15 % allowance for minimum-order quantities and spares.

## Cost drivers and what was traded

| Decision | Effect on cost | Why it was kept |
|---|---|---|
| Two certified 300 W modules instead of one module + two isolated DC/DC | Architecture A needs two 120 W isolated DC/DC converters; the quarter-brick listings found cost **$215–$450 each** (see `architecture.md`), several times one LOP-300 | Cheapest way to get two isolated, certified 24 V / 5 A outputs |
| LOP-300 (180 W convection) instead of LOP-200 (141.6 W) | about +$5–8 per module (E) | Thermal margin at 50 °C and 100 VAC; LOP-200 is the cost-down alternate if the installation is cooler (D-3) |
| eFuse per channel instead of a fuse | about +$5 per channel incl. blocking FET (E) | Fast current limit at 6 A, OVP cut-off, thermal shutdown, auto-retry, reverse blocking; a fuse gives none of this and needs replacing |
| 2 oz copper | about +20–30 % on the bare PCB (E) | Current handling and heat spreading for the eFuse with 2 layers only (no 4-layer board) |
| Board size 205 × 180 mm (v2) | dominated by the two 101.6 × 50.8 mm modules; v2 adds a 54 mm logic band | Isolation is never reduced to save area |
| v2 network option | about {m(net2[1])} per board at 100 pcs (all E) plus about $6 extra assembly | Isolated Modbus TCP monitoring and remote OFF (D-22); a cost-down v2 build can leave the 3xx and 1xx/2xx parts unpopulated, the v1 function is unchanged |

## Lead time, single-source and availability risks

| Part | Risk | Mitigation |
|---|---|---|
| LOP-300-24 | Single manufacturer; large-volume pricing unknown | LOP-200-24 is mechanically identical (lower convection rating); CUS200M-24 is an electrical alternate with a different outline |
| TPS26631PWPR | Single source (TI) | TPS2663 family variants; layout keeps standard HTSSOP-20 land pattern |
| CSD19537Q3, XAL1010 | Single source each | Pin-compatible MOSFETs from other makers exist (verify); inductor alternate needs a new footprint |
| KEMET R463F310040M1M | One listing showed this R46 variant as discontinued | Any approved X2 0.1 µF 310 VAC part with 10 mm pitch |
| WAGO 236-203, TMOV14RP275E, Phoenix 1715721 | Datasheets not obtained (download blocked); ratings partly unverified | Verify before ordering; alternates listed in `bom.csv` |
| Prices marked E | Uncertain pricing | Replace with quotes; the module price dominates and is the one that was checked |
"""
open(os.path.join(BOM, 'cost_analysis.md'), 'w').write(md)
print('BOM total per board: 1 pc %s, 100 pc %s, 1000 pc %s; %d placed parts, %d unique' % (m(tot[0]), m(tot[1]), m(tot[2]), n_parts, uniq))
