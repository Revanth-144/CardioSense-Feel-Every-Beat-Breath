# ============================================================================
# Project Name: CardioSense - Feel Every Beat & Breath (ECG & Impedance Pneumography)
# Objective: A compact wearable patch using four electrodes records ECG and respiration,
#            wirelessly displaying data—enabling continuous, convenient personal health
#            monitoring at home.
# Target Platform: Raspberry Pi Pico W (RP2040 / MicroPython)
# IDE/Toolchain: Thonny IDE (https://thonny.org/)
# Team Name: MON-11 (EDL 2026)
#
#
# Detailed Project Description:
# This project contains the firmware for a compact, wearable health patch 
# designed for continuous, at-home personal health monitoring. Utilizing a 
# standard 4-electrode setup, the device reads clinical-grade physiological 
# signals through a Texas Instruments ADS1292R analog front-end.
# 
# Raspberry Pi Pico W interfaces with a Texas Instruments ADS1292R analog front-end sensor 
# via SPI to capture two critical human vitals simultaneously:
# 1. Electrocardiogram (ECG) for real-time heart rate (BPM).
# 2. Impedance Pneumography for physical respiration (breathing) waves.
# 
# The onboard Pico W acts as the brain of the patch, processing raw sensor data 
# through a custom Digital Signal Processing (DSP) pipeline to filter out 
# electrical noise from the noisy biological data in real-time. It applies 
# dynamic despiking, high/low pass filters, and baseline drift compensation. 
# It securely broadcasts its own Wi-Fi Access Point, allowing users to connect over 
# any smartphone or computer to view their live vitals on a built-in web dashboard 
# via a high-speed WebSocket connection. When a user connects to the Pico's Wi-Fi 
# and opens the IP address in a browser, it serves an HTML/JS dashboard. It then 
# establishes a high-speed WebSocket connection to stream the filtered medical data 
# at ~50 frames per second, plotting live physiological waveforms directly on the 
# screen without needing any external internet connection.
#
#
# WiFi-AP Network Credentials:
# SSID: ECG_MONITOR
# Password: 12345678
# IP Address: http://192.168.4.1
# ============================================================================


import network
import socket
import time
import binascii
import hashlib
from machine import Pin, SPI

# ── 1. SENSOR COMMUNICATION SETUP (SPI) ───────────────────────────
# We use SPI (Serial Peripheral Interface) to talk to the ADS1292R sensor. 
# Think of it as a high-speed dedicated bridge between the Pico and the sensor.
SPI_BUS  = 0
SPI_FREQ = 1_000_000

PIN_SCK  = 2  # The clock signal that keeps the data in sync
PIN_MOSI = 3  # Master Out, Slave In (Pico sending commands to sensor)
PIN_MISO = 4  # Master In, Slave Out (Sensor sending health data to Pico)
PIN_CS   = 5  # Chip Select (Tells the sensor we want to talk to it)
PIN_RESET = 7 # Pin to physically reset the sensor
PIN_START = 8 # Pin to tell the sensor to start reading the body
PIN_DRDY  = 6 # Data Ready (Sensor taps the Pico on the shoulder when a reading is done)

# Sensor-specific command codes to control its state
CMD_SDATAC = 0x11
CMD_RDATAC = 0x10
CMD_START  = 0x08
T_SDECODE_US = 50 

# Math constants to convert raw sensor gibberish into actual millivolts (mV)
VREF = 2.42
GAIN = 6
LSB_SIZE = (2 * VREF) / (GAIN * 16777216)

# ── 2. HEART SIGNAL CLEANING & MATH (DSP) ────────────────────────
class ECGProcessor:
    """
    This class acts like a pair of glasses for our data. It filters out the noise
    and background static so we can clearly see the sharp peaks of a heartbeat.
    """
    def __init__(self):
        # Variables to remember previous data points for our smoothing filters
        self.hp_x = 0.0
        self.hp_y = 0.0
        self.lp_y = 0.0
        self.alpha_hp = 0.98  # High-pass filter (removes slow wandering baseline)
        self.alpha_lp = 0.3   # Low-pass filter (smooths out sharp electrical noise)

        self.prev_visual = 0.0
        self.prev_slope = 0.0
        
        self.running_max = 0.1  
        self.dynamic_threshold = 0.0
        
        self.last_beat_time = 0
        self.current_bpm = 0

    def process(self, sample, current_time_ms):
        # Clean the signal by running it through our math filters
        hp = self.alpha_hp * (self.hp_y + sample - self.hp_x)
        self.hp_x = sample
        self.hp_y = hp
        self.lp_y = self.lp_y + self.alpha_lp * (hp - self.lp_y)
        visual_wave = self.lp_y

        # Look at the shape of the wave to find the top of the heartbeat peak
        slope = visual_wave - self.prev_visual
        is_peak_now = False

        # Constantly adjust our detection threshold so it adapts to different bodies
        if visual_wave > self.running_max:
            self.running_max = visual_wave
            
        self.running_max *= 0.9995 
        self.dynamic_threshold = self.running_max * 0.60

        # If it's been long enough since the last beat, and the wave is high enough...
        if current_time_ms - self.last_beat_time > 250:
            if visual_wave > self.dynamic_threshold:
                # If the wave was going up, but is now going down, we hit a peak!
                if self.prev_slope > 0 and slope <= 0:
                    is_peak_now = True
                    rr_interval = current_time_ms - self.last_beat_time
                    # Calculate Beats Per Minute (BPM) based on time between peaks
                    if 250 < rr_interval < 2000: 
                        self.current_bpm = int(60000 / rr_interval)
                    self.last_beat_time = current_time_ms

        self.prev_visual = visual_wave
        self.prev_slope = slope

        return visual_wave, self.current_bpm, is_peak_now

# ── 3. THE DASHBOARD WEBPAGE (HTML/JS/CSS) ──────────────────────
# This is the visual interface users see when they connect to the Pico's Wi-Fi.
# It plots the live graphs using a WebSocket connection.
INDEX_HTML = """<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Clinical ECG & Respiration Monitor</title>
<style>
body { margin: 0; background: #0b0b0b; color: white; font-family: Arial; }
#top { text-align: center; font-size: 30px; padding: 15px; position: relative; }
#main { display: flex; height: 90vh; }
#left { width: 30%; padding: 20px; display: flex; flex-direction: column; }
#right { width: 70%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 20px; padding: 20px; }
canvas { background: black; border: 1px solid white; border-radius: 5px; }
#rawContainer { flex: 1; overflow-y: auto; background: #111; border: 1px solid #444; padding: 10px; font-size: 13px; font-family: monospace; }
.rawRow { margin-bottom: 4px; border-bottom: 1px solid #222; padding-bottom: 2px; }

/* Styles for the new Control Panel */
#controls { position: absolute; right: 20px; top: 15px; font-size: 14px; background: #222; padding: 10px 15px; border-radius: 8px; display: flex; gap: 15px; align-items: center; border: 1px solid #555; }
#controls label { cursor: pointer; display: flex; align-items: center; gap: 5px; }
#despikeThresh { width: 50px; background: #111; color: lime; border: 1px solid #555; text-align: center; padding: 2px; border-radius: 3px; font-weight: bold;}
</style>
</head>
<body>
<div id="top">
    ❤️ Live Vitals Stream | HR: <span id="hr" style="color: #FF5555; font-weight: bold;">--</span> BPM
    
    <div id="controls">
        <label><input type="checkbox" id="despikeToggle" checked> Despiker Active</label>
        <label>Limit: <input type="number" id="despikeThresh" value="5.0" step="0.5"> mV</label>
    </div>
</div>
<div id="main">
    <div id="left">
        <h2>Raw-Data (mV)</h2>
        <div id="rawContainer"></div>
    </div>
    <div id="right">
        <canvas id="respCanvas" width="800" height="300"></canvas>
        <canvas id="ecgCanvas" width="800" height="300"></canvas>
    </div>
</div>

<script>
let gateway = `ws://${location.host}/ws`;
let websocket;

let canvas = document.getElementById("ecgCanvas");
let ctx = canvas.getContext("2d");
let respCanvas = document.getElementById("respCanvas");
let respCtx = respCanvas.getContext("2d");
let rawContainer = document.getElementById("rawContainer");

let maxRows = 100;
const timeWindow = 5; 
let dataBuffer = [];      
let respDataBuffer = [];  

// --- Bi-directional Control Logic ---
function sendConfig() {
    if (websocket && websocket.readyState === WebSocket.OPEN) {
        let isEnabled = document.getElementById("despikeToggle").checked ? 1 : 0;
        let threshold = document.getElementById("despikeThresh").value;
        // Send a formatted string back to the Pico W
        websocket.send(`CONFIG,${isEnabled},${threshold}`);
    }
}

document.getElementById("despikeToggle").addEventListener("change", sendConfig);
document.getElementById("despikeThresh").addEventListener("change", sendConfig);
// ------------------------------------

function drawAxes() {
    ctx.fillStyle = "black";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#222"; 
    ctx.lineWidth = 1;
    for (let i = 0; i <= 5; i++) {
        let y = i * canvas.height / 5;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(canvas.width, y); ctx.stroke();
    }
    for (let i = 0; i <= 5; i++) {
        let x = i * canvas.width / 5;
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
    }
}

function drawRespAxes() {
    respCtx.fillStyle = "black";
    respCtx.fillRect(0, 0, respCanvas.width, respCanvas.height);
    respCtx.strokeStyle = "#222"; 
    respCtx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
        let y = i * respCanvas.height / 4;
        respCtx.beginPath(); respCtx.moveTo(0, y); respCtx.lineTo(respCanvas.width, y); respCtx.stroke();
    }
    for (let i = 0; i <= 5; i++) {
        let x = i * respCanvas.width / 5;
        respCtx.beginPath(); respCtx.moveTo(x, 0); respCtx.lineTo(x, respCanvas.height); respCtx.stroke();
    }
}

function initWebSocket() {
    websocket = new WebSocket(gateway);
    
    websocket.onopen = function(event) {
        // Send the initial UI values to the Pico as soon as it connects
        sendConfig();
    };

    websocket.onmessage = function(event) {
        let data = event.data.split(",");
        let timestamp = parseInt(data[0]);
        let ecg = parseFloat(data[1]);
        let bpm = parseInt(data[2]);
        let isPeak = parseInt(data[3]) === 1; 
        let resp = parseFloat(data[4]); 

        if (bpm > 0) {
            document.getElementById("hr").innerText = bpm;
        }

        appendRawData(timestamp, ecg, resp);
        updateGraph(timestamp, ecg, isPeak); 
        updateRespGraph(timestamp, resp);    
    };
    websocket.onclose = function() {
        setTimeout(initWebSocket, 2000); 
    };
}

function appendRawData(timestamp, ecg, resp) {
    let seconds = (timestamp / 1000).toFixed(3);
    let row = document.createElement("div");
    row.className = "rawRow";
    row.innerHTML = "t: " + seconds + "s | ECG: " + ecg.toFixed(3) + " | RESP: " + resp.toFixed(3);
    rawContainer.appendChild(row);
    if (rawContainer.children.length > maxRows) {
        rawContainer.removeChild(rawContainer.firstChild);
    }
    rawContainer.scrollTop = rawContainer.scrollHeight;
}

function drawArrowHead(context, x, y, direction) {
    context.beginPath();
    context.moveTo(x, y);
    if (direction === 'left') {
        context.lineTo(x + 8, y - 4); context.lineTo(x + 8, y + 4);
    } else {
        context.lineTo(x - 8, y - 4); context.lineTo(x - 8, y + 4);
    }
    context.fill();
}

function updateGraph(timestamp, val, isPeak) {
    dataBuffer.push({t: timestamp, v: val, p: isPeak});
    let cutoffTime = timestamp - (timeWindow * 1000);
    while (dataBuffer.length > 0 && dataBuffer[0].t < cutoffTime) dataBuffer.shift();

    let currentValues = dataBuffer.map(d => d.v);
    let currentMin = Math.min(...currentValues);
    let currentMax = Math.max(...currentValues);
    let range = currentMax - currentMin;
    if (range === 0) range = 1.0; 
    let yMin = currentMin - (range * 0.15);
    let yMax = currentMax + (range * 0.15);

    drawAxes();

    ctx.strokeStyle = "#00FF00"; 
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.beginPath();
    for (let i = 0; i < dataBuffer.length; i++) {
        let pt = dataBuffer[i];
        let x = ((pt.t - cutoffTime) / (timeWindow * 1000)) * canvas.width;
        let y = canvas.height - ((pt.v - yMin) / (yMax - yMin)) * canvas.height;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    }
    ctx.stroke();

    for (let i = 0; i < dataBuffer.length; i++) {
        let pt = dataBuffer[i];
        if (pt.p) {
            let x = ((pt.t - cutoffTime) / (timeWindow * 1000)) * canvas.width;
            let y = canvas.height - ((pt.v - yMin) / (yMax - yMin)) * canvas.height;
            ctx.strokeStyle = "rgba(255, 0, 0, 0.4)";
            ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
            ctx.fillStyle = "red";
            ctx.beginPath(); ctx.arc(x, y, 6, 0, 2 * Math.PI); ctx.fill();
        }
    }

    ctx.fillStyle = "#FF1493"; ctx.font = "bold 18px Arial"; ctx.textAlign = "left";
    ctx.fillText("ECG PLOT (mV)", ecgCanvas.width - 10, 25); 

    ctx.fillStyle = "yellow"; ctx.font = "12px Arial"; ctx.textAlign = "left";
    for (let i = 0; i <= 5; i++) {
        let yPos = i * canvas.height / 5;
        let valAtY = yMax - (i / 5) * (yMax - yMin);
        let textY = yPos + 4;
        let label = valAtY.toFixed(2);
        if (i === 0) { textY = yPos + 15; label = "Max: " + label + " mV"; }
        if (i === 5) { textY = yPos - 5; label = "Min: " + label + " mV"; }
        ctx.fillText(label, 5, textY);
    }

    ctx.fillStyle = "#888"; ctx.textAlign = "center"; ctx.font = "12px Arial";
    for (let i = 0; i <= 5; i++) {
        let x = i * canvas.width / 5;
        let timeLabel = "-" + (5 - i) + "s";
        if (i === 5) timeLabel = "Now";
        if (x === 0) x = 15;
        if (x === canvas.width) x = canvas.width - 15;
        ctx.fillText(timeLabel, x, canvas.height - 5);
    }

    let visiblePeaks = dataBuffer.filter(pt => pt.p);
    if (visiblePeaks.length >= 2) {
        ctx.strokeStyle = "#FF1493"; ctx.fillStyle = "#FF1493"; ctx.lineWidth = 1;
        for (let j = 1; j < visiblePeaks.length; j++) {
            let p1 = visiblePeaks[j - 1], p2 = visiblePeaks[j];
            let x1 = ((p1.t - cutoffTime) / (timeWindow * 1000)) * canvas.width;
            let x2 = ((p2.t - cutoffTime) / (timeWindow * 1000)) * canvas.width;
            let timeDiff = p2.t - p1.t;
            let lineY = 60; 
            ctx.beginPath(); ctx.moveTo(x1, lineY); ctx.lineTo(x2, lineY); ctx.stroke();
            drawArrowHead(ctx, x1, lineY, 'left'); drawArrowHead(ctx, x2, lineY, 'right');
            ctx.beginPath(); ctx.moveTo(x1, lineY - 10); ctx.lineTo(x1, lineY + 30);
            ctx.moveTo(x2, lineY - 10); ctx.lineTo(x2, lineY + 30); ctx.stroke();
            ctx.textAlign = "center"; ctx.font = "bold 14px Arial";
            ctx.fillText(`${timeDiff} ms`, (x1 + x2) / 2, lineY - 8);
        }
    }
}

function updateRespGraph(timestamp, val) {
    respDataBuffer.push({t: timestamp, v: val});
    let cutoffTime = timestamp - (timeWindow * 1000);
    while (respDataBuffer.length > 0 && respDataBuffer[0].t < cutoffTime) respDataBuffer.shift();

    let currentValues = respDataBuffer.map(d => d.v);
    let currentMin = Math.min(...currentValues);
    let currentMax = Math.max(...currentValues);
    let range = currentMax - currentMin;
    if (range === 0) range = 1.0; 
    let yMin = currentMin - (range * 0.15);
    let yMax = currentMax + (range * 0.15);

    drawRespAxes();

    respCtx.strokeStyle = "#55AAFF"; respCtx.lineWidth = 2; respCtx.lineJoin = "round"; respCtx.beginPath();
    for (let i = 0; i < respDataBuffer.length; i++) {
        let pt = respDataBuffer[i];
        let x = ((pt.t - cutoffTime) / (timeWindow * 1000)) * respCanvas.width;
        let y = respCanvas.height - ((pt.v - yMin) / (yMax - yMin)) * respCanvas.height;
        if (i === 0) respCtx.moveTo(x, y); else respCtx.lineTo(x, y);
    }
    respCtx.stroke();

    respCtx.fillStyle = "#FF1493"; respCtx.font = "bold 18px Arial"; respCtx.textAlign = "right";
    respCtx.fillText("Impedance Pneumography (mV)", respCanvas.width - 10, 25);

    respCtx.fillStyle = "yellow"; respCtx.font = "12px Arial"; respCtx.textAlign = "left";
    for (let i = 0; i <= 4; i++) {
        let yPos = i * respCanvas.height / 4;
        let valAtY = yMax - (i / 4) * (yMax - yMin);
        let textY = yPos + 4;
        let label = valAtY.toFixed(2);
        if (i === 0) { textY = yPos + 15; label = "Max: " + label + " mV"; }
        if (i === 4) { textY = yPos - 5; label = "Min: " + label + " mV"; }
        respCtx.fillText(label, 5, textY);
    }
    
    respCtx.fillStyle = "#888"; respCtx.textAlign = "center"; respCtx.font = "12px Arial";
    for (let i = 0; i <= 5; i++) {
        let x = i * respCanvas.width / 5;
        let timeLabel = "-" + (5 - i) + "s";
        if (i === 5) timeLabel = "Now";
        if (x === 0) x = 15;
        if (x === respCanvas.width) x = respCanvas.width - 15;
        respCtx.fillText(timeLabel, x, respCanvas.height - 5);
    }
}

window.onload = function() { drawAxes(); drawRespAxes(); initWebSocket(); };
</script>
</body>
</html>
"""

# ── 4. SENSOR HARDWARE DRIVER ────────────────────────────
class ADS1292R:
    """
    This manages the physical interaction with the ADS1292R chip. It knows exactly 
    what binary commands to send to configure the sensor's internal registers.
    """
    def __init__(self):
        # Configure the hardware SPI pins
        self.spi = SPI(SPI_BUS, baudrate=SPI_FREQ, polarity=0, phase=1, bits=8,
                       firstbit=SPI.MSB, sck=Pin(PIN_SCK),
                       mosi=Pin(PIN_MOSI), miso=Pin(PIN_MISO))
        self.cs    = Pin(PIN_CS, Pin.OUT, value=1)
        self.drdy  = Pin(PIN_DRDY, Pin.IN, Pin.PULL_UP)
        self.start = Pin(PIN_START, Pin.OUT, value=0)
        self.reset = Pin(PIN_RESET, Pin.OUT, value=1)

    # Helper functions to tell the chip we are starting or ending a command
    def _cs_low(self): self.cs.value(0)
    def _cs_high(self):
        time.sleep_us(10)
        self.cs.value(1)

    def write_reg(self, addr, value):
        # Write a specific setting into the sensor's memory (register)
        self._cs_low()
        self.spi.write(bytes([0x40 | addr, 0x00, value]))
        time.sleep_us(T_SDECODE_US)
        self._cs_high()

    def read_reg(self, addr):
        # Read a specific setting from the sensor's memory
        self._cs_low()
        self.spi.write(bytes([0x20 | addr, 0x00]))
        time.sleep_us(T_SDECODE_US)
        val = self.spi.read(1)
        self._cs_high()
        return val[0]

    def send_cmd(self, cmd):
        # Send a general command (like "Start Reading")
        self._cs_low()
        self.spi.write(bytes([cmd]))
        time.sleep_us(T_SDECODE_US)
        self._cs_high()

    def reset_device(self):
        # Hard reset the sensor to start fresh
        self.reset.value(0)
        time.sleep_ms(10)
        self.reset.value(1)
        time.sleep_ms(100)

    def begin_external_ch2(self):
        # Configure the sensor specifically for taking clinical ECG & Respiration
        self.reset_device()
        self.send_cmd(CMD_SDATAC) # Stop continuous reading so we can configure it
        time.sleep_ms(10)

        # Basic setup: sample rate and internal reference voltage
        self.write_reg(0x01, 0x02) # Take 500 samples per second
        self.write_reg(0x02, 0xA0) # Turn on internal reference voltage
        time.sleep_ms(10)
        self.write_reg(0x03, 0x10) 
        
        # Proper hardware configuration for the body channels
        self.write_reg(0x04, 0x00) # Channel 1 ON (Respiration)
        self.write_reg(0x05, 0x00) # Channel 2 ON (ECG), Gain set to 6x
        self.write_reg(0x06, 0x00) 
        self.write_reg(0x07, 0x00) 
        self.write_reg(0x09, 0xC2) # Phase Detuned for respiration
        self.write_reg(0x0A, 0x03) 
        self.write_reg(0x0B, 0x0C) 

        self.start.value(1)
        time.sleep_ms(1)
        self.send_cmd(CMD_START) # Tell it to begin acquiring data
        time.sleep_ms(1)
        self.send_cmd(CMD_RDATAC) # Tell it to stream data continuously

    def read_data(self):
        # Pull the fresh 9 bytes of data the sensor just captured
        buf = bytearray(9)
        self._cs_low()
        self.spi.readinto(buf)
        self._cs_high()
        
        # Unpack the raw bytes into integers for Channel 1 and 2
        ch1 = (buf[3] << 16) | (buf[4] << 8) | buf[5]
        if ch1 & 0x800000:
            ch1 -= 0x1000000
            
        ch2 = (buf[6] << 16) | (buf[7] << 8) | buf[8]
        if ch2 & 0x800000:
            ch2 -= 0x1000000
            
        return ch1, ch2

# ── 5. WEBSOCKET NETWORK HELPERS ────────────────────────────
# These functions handle the real-time data streaming pipeline to the web browser.
def ws_handshake(client, req):
    # Perform the "secret handshake" to upgrade an HTTP connection to a WebSocket
    for line in req.split('\r\n'):
        if 'Sec-WebSocket-Key:' in line:
            key = line.split(':')[1].strip()
            magic = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
            resp_key = binascii.b2a_base64(hashlib.sha1(key.encode()+magic).digest())[:-1]
            client.send(b"HTTP/1.1 101 Switching Protocols\r\n"
                        b"Upgrade: websocket\r\n"
                        b"Connection: Upgrade\r\n"
                        b"Sec-WebSocket-Accept: " + resp_key + b"\r\n\r\n")

def ws_send(client, text):
    # Package and push our text data over the WebSocket
    data = text.encode()
    client.send(bytearray([0x81, len(data)]) + data)

def ws_read(client):
    # Safely check if the browser sent us any commands without freezing the program
    try:
        header = client.recv(2)
        if not header: return None
        opcode = header[0] & 0x0F
        if opcode == 8: return "CLOSE"
        if opcode == 1:
            length = header[1] & 0x7F
            mask = client.recv(4)
            data = client.recv(length)
            unmasked = bytearray([data[i] ^ mask[i % 4] for i in range(len(data))])
            return unmasked.decode('utf-8')
    except OSError:
        pass # Expected when no message is waiting
    except Exception as e:
        pass
    return None

# ── 6. MAIN PROGRAM EXECUTION LOOP ───────────────────────────
if __name__ == '__main__':
    # Turn on the onboard LED so we know it's running
    led = Pin("LED", Pin.OUT)
    led.on()
    
    # Create our Wi-Fi Access Point
    ap = network.WLAN(network.AP_IF)
    ap.config(essid="ECG_MONITOR", password="12345678")
    ap.active(True)
    while not ap.active():
        pass
    print("Wi-Fi AP Started: http://192.168.4.1")

    # Initialize the Sensor and our Math Filters
    adc = ADS1292R()
    adc.begin_external_ch2()
    ecg_processor = ECGProcessor()

    # Open up a web server port to listen for users connecting
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('', 80))
    s.listen(1)

    # Variables to handle filtering out crazy spikes from user movement
    last_valid_ecg = 0.0
    last_valid_resp = 0.0
    samples_read = 0 
    
    # Default settings (can be changed later by the browser dashboard)
    despike_enabled = True
    despike_threshold = 5.0
    
    while True:
        try:
            # Wait for a user to connect to the Wi-Fi and load the IP address
            client, addr = s.accept()
            req = client.recv(1024).decode()

            if "GET /ws" in req:
                # User asked for real-time streaming, start the WebSocket
                ws_handshake(client, req)
                client.setblocking(False)
                last_send = time.ticks_ms()
                
                peak_latch = False 

                # Set up a smoothing bucket for respiration
                resp_window_size = 15
                resp_buffer = [0.0] * resp_window_size
                resp_sum = 0.0
                resp_idx = 0
                
                # --- INNER STREAMING LOOP ---
                while True:
                    # 1. Check if the user clicked anything on the dashboard
                    incoming_cmd = ws_read(client)
                    if incoming_cmd:
                        if incoming_cmd == "CLOSE":
                            break
                        if incoming_cmd.startswith("CONFIG"):
                            _, en_str, thresh_str = incoming_cmd.split(",")
                            despike_enabled = (en_str == "1")
                            despike_threshold = float(thresh_str)
                            print(f"Updated: Despiker={despike_enabled}, Threshold={despike_threshold}mV")

                    # 2. Wait exactly until the hardware says it has a new reading
                    while adc.drdy.value() == 1:
                        pass

                    raw_ch1, raw_ch2 = adc.read_data()
                    voltage_mv = (raw_ch2 * LSB_SIZE) * 1000
                    raw_resp_voltage_mv = (raw_ch1 * LSB_SIZE) * 1000
            
                    # 3. Apply the Despiking Filter (Removes glitchy jumps)
                    if despike_enabled:
                        if samples_read < 100:
                            # Let the system stabilize first
                            last_valid_ecg = voltage_mv
                            last_valid_resp = raw_resp_voltage_mv
                            samples_read += 1
                        else:
                            # If the jump is too high, ignore it and use the last good value
                            if abs(voltage_mv - last_valid_ecg) > despike_threshold:
                                voltage_mv = last_valid_ecg
                            else:
                                last_valid_ecg = voltage_mv
                                
                            if abs(raw_resp_voltage_mv - last_valid_resp) > despike_threshold:
                                raw_resp_voltage_mv = last_valid_resp
                            else:
                                last_valid_resp = raw_resp_voltage_mv
                    else:
                        # Keep trackers updated even if off, so turning it on is smooth
                        last_valid_ecg = voltage_mv
                        last_valid_resp = raw_resp_voltage_mv
                        samples_read = 100
                            
                    # 4. Smooth out the respiration wave 
                    resp_sum -= resp_buffer[resp_idx]
                    resp_buffer[resp_idx] = raw_resp_voltage_mv
                    resp_sum += raw_resp_voltage_mv
                    resp_idx = (resp_idx + 1) % resp_window_size
                    smoothed_resp_mv = resp_sum / resp_window_size
                    
                    current_time = time.ticks_ms()

                    # 5. Look for heartbeats
                    filtered_mv, bpm, is_peak = ecg_processor.process(voltage_mv, current_time)
                    
                    if is_peak:
                        peak_latch = True

                    # 6. Send the compiled package to the web browser (~50 times a second)
                    if time.ticks_diff(current_time, last_send) >= 20 or peak_latch:
                        try:
                            flag = 1 if peak_latch else 0
                            ws_send(client, f"{current_time},{filtered_mv:.3f},{bpm},{flag},{smoothed_resp_mv:.3f}")
                            
                            last_send = current_time
                            peak_latch = False 
                        except:
                            break # Connection dropped, break the loop
            
            else:
                # If they just visited the plain IP address, serve them the HTML dashboard
                client.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n")
                client.sendall(INDEX_HTML.encode('utf-8'))
                client.close()
                
        except KeyboardInterrupt:
            # Clean shutdown if we manually stop the script
            adc.send_cmd(CMD_SDATAC)
            adc.start.value(0)
            print("Hardware Halted.")
            break
        except Exception as e:
            print(f"Error: {e}")