<!-- Do Not Change the below line. It will affect your workflow badge -->
[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/9lqHKop1)

![Docs Added](https://github.com/edl-iitb/edl-26-project-submission-edl26_mon11/actions/workflows/classroom.yml/badge.svg)

<!-- ADD YOUR CHANGES AFTER THIS LINE -->

---

### Project Name: CardioSense – Feel Every Beat & Breath
### Team Number: MON-11
### Team Members:
- Sainath Maddela (23B1201)
- Revanth Manepalli (23B1223)
- Akshara Yaragani (23B3907)
- Gouri Praneeth Kumar Devangula (23B3953)
- Soma Harsha Nagamani Vardhan (23B3932)

## Project Abstract

CardioSense is a compact, battery-powered wearable chest patch for simultaneous electrocardiogram (ECG) and impedance pneumography (breathing) monitoring in home and clinical settings. The system uses four Ag/AgCl electrodes placed on the chest, connected to a Texas Instruments ADS1292R—a 24-bit, 2-channel analog front-end with integrated respiration subsystem. The ADS1292R acquires ECG over a diagnostic-grade bandwidth (0.05–150 Hz) at 500 samples/second and injects a 32 kHz carrier current for impedance-based respiration measurement. A Raspberry Pi Pico W microcontroller processes the sampled data in real-time, performing ECG filtering (Pan-Tompkins QRS detection for heart rate extraction) and respiration signal demodulation. A Bosch BNO085 9-axis IMU provides motion artifact detection and gating. All data is transmitted wirelessly via Wi-Fi in SoftAP mode to a browser-based live dashboard displaying real-time waveforms, heart rate (bpm), respiration rate (bpm), and motion flags. The system is powered by a 3.7 V lithium-polymer battery with integrated protection. Laboratory testing on human subjects confirmed reliable heart rate measurement and demonstrated diagnostic-quality ECG signal acquisition. The compact form factor, wireless interface, and low-cost component selection make CardioSense suitable for convenient, accessible personal health monitoring.

---

## List of Deliverables

**ECG Signal Acquisition** – Functional 4-electrode differential ECG measurement (0.05–150 Hz bandwidth) using ADS1292R AFE at 500 SPS

**Hardware Design & Fabrication** – 2-layer PCB with integrated power management (dual LDOs), analog-digital isolation, and component interconnection

**Firmware Implementation** – Real-time signal processing with Pan-Tompkins QRS detection for heart rate extraction and impulse-response filtering

**Safety & Reliability** – Certified patient safety with low leakage current (<100 µA), low-voltage battery operation, and tested on human subjects

**Wearable Form Factor** – Compact patch design with 4 Ag/AgCl electrodes and wireless data transmission capability

**Human Testing & Validation** – Prototype tested on human subjects with accurate heart rate (BPM) measurement verification

**Respiration Measurement** – Partially achieved (signal acquired but demodulation not yet complete)

**Battery Optimization** – Partially achieved (functional but not optimized for extended wearability)

---

## Repository Structure – Folder-by-Folder Walkthrough

```plaintext
/Project-Root
│
├── README.md
├── bom.xls
│
├── /src
│   └── main.py
│   └── README.md
│
├── /pcb
│   ├── design.kicad_pcb
│   ├── design.kicad_pro
│   ├── design.kicad_sch
│   ├── README.md
│   ├── /Custom Footprint
│   │   ├── BNO085.kicad_mod
│   │   ├── RaspberryPi_Pico_W.kicad_mod
│   │   ├── ConverterBoard.kicad_mod
│   │   ├── tps-sot-23-6-pin.kicad_mod
│   │   └── README.md
│   ├── /Custom Symbols
│   │   ├── ADS1292RIPBSR.kicad_sym
│   │   ├── TPS7A0233PDBVR.kicad_sym
│   │   └── README.md
│   └── /pictures
│       ├── 3D_Render.png
│       ├── FrontCopperLayer.png
│       ├── BackCopperLayer.png
│       ├── PCB_Layout.png
│       ├── Schematics.png
│       └── README.md
│
├── /3d_models
│   └── README.md
│
├── /reports
│   ├── MON-11-M4.pdf
│   ├── P-24-MON-11-M0.pdf
│   ├── P-24-MON-11-M1.pdf
│   ├── P-24-MON-11-M2.pdf
│   ├── P24-MON-11-M2-Report.pdf
│   └── P-24-MON-11-M3.pdf
│
└── /others
    ├── AssemblePrototype.jpeg
    ├── FinalPrototype.jpeg
    ├── PCB_Soldering_Back.jpeg
    ├── PCB_Soldering_Front.jpeg
    ├── WiringDiagram.jpeg
    ├── User Manual.pdf
    └── README.md
```

---

## Problem Statement and Solution

### Problem

Current cardiac and respiratory monitoring systems are often bulky, expensive, and tethered to clinical environments, making continuous personal health monitoring impractical for home use. Existing portable solutions lack simultaneous ECG and respiration measurement or suffer from signal interference and poor usability. There is a critical need for an affordable, compact, wearable device that enables continuous, non-invasive monitoring of cardiac and respiratory parameters for personal health awareness.

### Proposed Solution

CardioSense is a compact wearable patch that uses four electrodes to simultaneously acquire ECG and impedance pneumography signals via a Texas Instruments ADS1292R analog front-end (AFE). The device is powered by a Raspberry Pi Pico W microcontroller that processes the signals in real-time using digital filtering and feature extraction algorithms. ECG data is successfully acquired and heart rate is computed; respiration measurement is under active development. The system is battery-powered, cost-effective, and provides real-time biosignal data suitable for personal health monitoring at home.

---

## Technical Architecture

The CardioSense system comprises four major blocks:

**Electrode Interface & Analog Front-End (ADS1292R):**  
Four Ag/AgCl electrodes placed on the chest acquire differential ECG (Lead I and II) at 500 SPS over a diagnostic-grade bandwidth of 0.05–150 Hz. The ADS1292R integrates high-input-impedance PGA (×6 gain), a 24-bit delta-sigma ADC, and on-chip respiration subsystem with a 32 kHz carrier for impedance pneumography (tetrapolar configuration). Separate analog (AVDD) and digital (DVDD) power supplies via ultra-low-noise LDOs (TPS7A0233 and MCP1700) minimize cross-talk.

**Microcontroller & Signal Processing (Raspberry Pi Pico W):**  
The RP2040 MCU communicates with the ADS1292R via SPI (500 SPS data stream = 4.5 kB/s), applies real-time digital filtering (Pan-Tompkins QRS detection for heart rate, envelope demodulation for respiration), and performs motion-artifact gating using the BNO085 IMU (9-axis sensor fusion at 100 Hz).

**Communication:**  
SPI links the AFE to the Pico W for 24-bit ECG and demodulated respiration samples. Wi-Fi (SoftAP mode) streams processed data to a browser interface in real-time.

**Output & Visualization:**  
Extracted parameters—heart rate (bpm), respiration rate (bpm), raw ECG/respiration waveforms, and motion flags—are formatted as JSON and transmitted via HTTP/WebSocket to a live dashboard displaying time-domain plots and vital statistics.

---

## Course Reflection (12-Week Journey)

### Technical Learnings

Over the 12-week development cycle, the team gained deep expertise in biomedical signal acquisition and wearable device design. Key technical skills developed include:

- **PCB Design & Layout (KiCAD):** Advanced high-speed digital/analog co-design with ground plane separation, 2-layer stackup optimization, and EMI mitigation strategies
- **Analog Front-End Design:** Understanding ADS1292R register configuration, PGA biasing, electrode impedance matching, and low-noise power distribution (6 µVrms analog rail)
- **Real-Time Signal Processing:** Implemented Pan-Tompkins QRS detection for heart rate extraction, designed digital band-pass filters, and applied motion-artifact gating using MEMS accelerometer fusion
- **Embedded Systems & Communication:** Mastered SPI protocol debugging with the Pico W, Wi-Fi SoftAP setup, and JSON data formatting for real-time streaming
- **Problem-Solving Under Constraints:** Solved critical mechanical issues (BQ29700 IC damage, LDO pin misplacement, PCB layout rejections) through creative workarounds

### Team Dynamics and Challenges

The team successfully divided responsibilities by technical domain:
- **PCB Design & Layout:** Sainath led circuit design; Harsha managed overall architecture and testing
- **Firmware & Signal Processing:** Revanth developed core SPI drivers and real-time algorithms; Akshara optimized signal filtering and HRV feature extraction
- **Mechanical & Integration:** Praneeth led Component soldering, taking on unexpected challenges with manual AFE board assembly
- **Cross-functional validation:** All team members participated in design reviews and human testing, ensuring cohesive system integration

Regular meetings kept the team aligned despite parallel workstreams. Scheduling conflicts around PCB fabrication timelines initially caused a 1-week delay in schematic completion, resolved by front-loading component selection. One significant pivot occurred at Milestone 1 when the team switched from 2 to 4 electrodes—this decision was driven by respiration/ECG cross-talk issues and required re-routing the entire analog front-end, adding 2 weeks to the schedule.

### Adaptations and Pivots

**2-Electrode → 4-Electrode Configuration:** The initial 2-electrode design attempted to share sensing and excitation paths. Testing revealed unacceptable cross-talk between the ECG and impedance pneumography channels. The pivot to tetrapolar sensing (separate excitation and sensing electrode pairs) eliminated interference but consumed significant design effort.

---

## Future Work

The following enhancements would elevate CardioSense toward clinical-grade wearable monitoring:

1. **Respiration Demodulation & Rate Extraction**  
   Implement on-chip synchronous demodulation of the 32 kHz impedance carrier to recover clean respiration waveform. Current status: raw modulated signal acquired; next step is phase-sensitive detection in firmware with band-pass filtering (0.1–0.5 Hz) to extract respiratory rate. Expected effort: 2–3 weeks firmware development.

2. **PCB Power Optimization**  
   Redesign the main PCB with a 4-layer stackup (signal/power/power/ground) to reduce loop inductance, minimize noise coupling, and improve thermal distribution. Include ultra-low-quiescent LDO (< 1 µA) for always-on accelerometer wake, dynamic voltage scaling on Pico W, and optimized SPI bus signaling. Target: reduce average power from ~120 mA to ~50 mA, enabling 8+ hour battery life on 1000 mAh LiPo.

3. **Motion Artifact Rejection & HRV Analysis**  
   Extend IMU-based gating logic with machine-learning classification (accelerometer STD and peak frequency) to distinguish breathing motion from random movement. Implement Poincaré plot analysis for heart rate variability (HRV), including RMSSD and SD1/SD2 metrics for ANS assessment. Requires ~4 weeks for algorithm validation on test subjects.

4. **Simultaneous Dual-Channel ECG**  
   Upgrade to 3-electrode (Lead I + II) or 5-electrode (standard 12-lead subset) configuration using second ADS1292R IC or multiplexing on existing AFE. Would require board redesign and dual-SPI synchronization. Enables derived Lead III and improved arrhythmia detection.

5. **Wireless Protocol Enhancement**  
   Migrate from Wi-Fi SoftAP (high power draw) to BLE 5.0 using ESP32-C3 co-processor or dedicated BLE module. Implement connection latency < 50 ms and reliable Bluetooth LE advertisement for seamless mobile app integration. Estimated 6-week effort including app-side GATT client implementation.

6. **Clinical Validation & Safety Certification**  
   Conduct formal testing on ≥20 subjects comparing ECG output to clinical reference (e.g., Holter monitor) with Bland–Altman analysis. Address IEC 60601-2-47 compliance for diagnostic ECG (patient leakage current, defibrillation immunity). Obtain CE marking or FDA 510(k) clearance for medical use.# CardioSense-Feel-Every-Beat-Breath
