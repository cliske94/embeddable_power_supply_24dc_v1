# Datasheets

Datasheets used in the design. Files in this folder were downloaded from the manufacturer on 2026-12-04.
"Not in folder" means the download was blocked from this machine. Get those from the manufacturer link below before
the design review; the ratings marked "verify" in `bom/bom.csv` depend on them.

| Part | Used for | File | Official source |
|---|---|---|---|
| Mean Well LOP-300-24 | PS1, PS2 | `LOP-300-SPEC.pdf` (rev. 2026-09-02) | https://www.meanwell.com (product LOP-300) |
| Mean Well LOP-200-24 | alternate module | `LOP-200-SPEC.pdf` | https://www.meanwell.com |
| Mean Well EPP-150/200/300 | architecture comparison | `EPP-150-SPEC.pdf`, `EPP-200-SPEC.pdf`, `EPP-300-SPEC.pdf` | https://www.meanwell.com |
| TDK-Lambda CUS200M | alternate module | `CUS200M_datasheet.pdf` | https://www.emea.lambda.tdk.com |
| TI TPS2663x | U1, U2 eFuse | `TPS2663_datasheet.pdf` | https://www.ti.com/product/TPS2663 |
| TI CSD19537Q3 | Q1, Q3 | `TI_CSD19537Q3.pdf` (SLPS549B) | https://www.ti.com/product/CSD19537Q3 |
| onsemi BSS138 | Q2, Q4 | `onsemi_BSS138.pdf` | https://www.onsemi.com |
| SCHURTER FAB 0031.3551 | F1 holder | `Schurter_FAB_fuseholder.pdf` | https://www.schurter.com |
| Littelfuse 215 series (021506.3MXP) | F1 fuse | **not in folder** | https://www.littelfuse.com (5×20 mm 215 series) |
| Littelfuse TMOV14RP275E | RV1 | **not in folder** | https://www.littelfuse.com (TMOV14R series) |
| Littelfuse SMCJ30A | D2, D5 | **not in folder** | https://www.littelfuse.com (SMCJ series) |
| Coilcraft XAL1010-222MED | L1, L2 | **not in folder** | https://www.coilcraft.com (XAL1010) |
| Panasonic EEU-FR1H471 | C4, C9 | **not in folder** | https://industrial.panasonic.com (FR series) |
| KEMET R463F310040M1M | C1 | **not in folder** | https://www.kemet.com (R46 series) |
| WAGO 236-203 | J1 | **not in folder** | https://www.wago.com (236 series) |
| Phoenix Contact 1715721 | J5, J7 | **not in folder** | https://www.phoenixcontact.com (MKDS 1,5/ 2-5,08) |
| JST VH (B2P3-VH, B6P-VH, VHR, SVH-21T) | J2–J4, J6, harnesses | **not in folder** | https://www.jst-mfg.com (VH connector) |
| Murata GRM, YAGEO RC, Lite-On LTST | passives, LEDs | **not in folder** | manufacturer websites |
| **v2 additions (downloaded 2026-12-07)** | | | |
| WIZnet W5500 | U304 Ethernet controller | `WIZnet_W5500.pdf` | https://docs.wiznet.io/Product/iEthernet/W5500 |
| WIZnet W5500 RJ45-with-magnetics reference schematic | MDI termination, J303 | `WIZnet_W5500_RJ45_reference.pdf` | https://docs.wiznet.io |
| ST STM32G0B1xB/xC/xE | U302 MCU | `ST_STM32G0B1.pdf` | https://www.st.com/en/microcontrollers-microprocessors/stm32g0b1cb.html |
| TI ISO1644 | U103, U203 I2C/GPIO isolators | `TI_ISO1644.pdf` | https://www.ti.com/product/ISO1644 |
| TI ADS1115 | U102, U202 ADC | `TI_ADS1115.pdf` | https://www.ti.com/product/ADS1115 |
| TI LM2936 | U101, U201 channel-side LDO | `TI_LM2936.pdf` | https://www.ti.com/product/LM2936 |
| Diodes AP7361C | U301 logic LDO | `Diodes_AP7361C.pdf` | https://www.diodes.com |
| XP Power ITQ series | PS101, PS201 isolated DC/DC | `XP_ITQ_series.pdf` | https://www.xppower.com (ITQ series) |
| HanRun HR911105A | J303 RJ45 with magnetics | **not in folder** (download failed); pinout from the KiCad footprint and the WIZnet reference | https://www.hanrun.com |
| Microchip 24AA02E48, Abracon ABLS, Samtec FTSH, E-Switch TL3342, KEMET C1808 2 kV, Murata BLM18 | U303, Y301, J301, SW301, C326, L301 | **not in folder** | manufacturer websites |

Values taken from datasheets not in this folder (for example the SMCJ30A clamp voltages and the XAL1010 DCR and
saturation current) came from the manufacturers' published tables as seen in search results. They are marked in
`safety/design_risks.md` (R-11) and must be checked against the real datasheet.
