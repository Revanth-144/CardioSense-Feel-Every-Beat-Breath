# Target Platform: Raspberry Pi Pico W

This directory contains the deployment code specifically tailored for the **Raspberry Pi Pico W**, which serves as the processing brain and wireless transmitter for the wearable patch.

## Platform Specifications
* **Microcontroller Platform:** Raspberry Pi Pico W (RP2040 Dual ARM Cortex-M0+ @ 133MHz)
* **Wireless Module:** Onboard CYW43439 (Configured exclusively in AP mode for secure, direct-to-device streaming)
* **Target Sensor:** Texas Instruments ADS1292R (Clinical-Grade 2-Channel 24-bit ADC, designed for portable, low-power medical applications)
* **Electrode Configuration:** 4-Electrode Setup (Routing both ECG and Impedance Pneumography signals) with ECG on Channel-2, Respiration signal on Channel-1
* **Software Environment:** MicroPython
* **IDE:** Thonny IDE (https://thonny.org/)

## Communication Protocols Used
1. **SPI (Serial Peripheral Interface):** The ultra-fast hardware bridge between the RP2040 core and the ADS1292R sensor, operating at 1 MHz (Polarity 0, Phase 1) to ensure zero data loss during high-speed sampling.
2. **HTTP:** Utilized during the initial connection phase to serve the static dashboard interface from the microcontroller's memory to the user's device.
3. **WebSocket:** The core telemetry protocol. Provides a low-latency, bi-directional data pipeline for streaming live wave packets to the frontend and receiving dynamic filter configurations from the user interface back to the microcontroller.

## Compile & Flash Steps
1. **Environment Setup:** Download and install [Thonny IDE](https://thonny.org/).
2. **Firmware Check:** Press and hold the BOOTSEL button on the device, connect the USB cable to the host computer, and release the button. In Thonny, configure the interpreter to install the MicroPython UF2 firmware by selecting the Target Model (Raspberry Pi Pico W), MicroPython Family (RP2), Variant (Raspberry Pi Pico W), and the latest stable version.
3. **Connect IDE:** Open Thonny, click the bottom right interpreter menu, and select **MicroPython (Raspberry Pi Pico)**.
4. **Deploy Code:** Open the `main.py` file located in this directory within Thonny.
5. **Save to Device:** Use `File > Save As...`, select **Raspberry Pi Pico**, and save the file exactly as `main.py`. This ensures the patch automatically starts monitoring the moment it is connected to power.
6. **Execution:** Disconnect the USB cable from the computer. Turn on the power supply using the switch provided on the connected battery module. The WiFi-AP Network will initialize, and the data streaming will begin.

## Block Diagram illustrating the system architecture of the project
<img width="1600" height="872" alt="image" src="https://github.com/user-attachments/assets/8b3a9af6-77fb-4703-a9f9-ee1159898959" />
