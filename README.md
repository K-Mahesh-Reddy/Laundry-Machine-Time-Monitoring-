# Smart Laundry Monitor & Control System

An IoT and Computer Vision-based system to monitor washing machines in real-time. It uses an ESP32-CAM to read the machine's 7-segment display, an ESP32 with a keypad to register user phone numbers, a Flask backend for image processing, and a web dashboard for live status. It also includes a Tkinter-based GUI for simulating the washing machine panel.

## System Architecture

1. **ESP32-CAM**: Takes pictures of the washing machine display and sends them to the Flask server every 10 seconds.
2. **Flask Backend (`receiver.py`)**: Receives the images, uses OpenCV (`cv_processor.py`) to read the green 7-segment display (detecting time left), and determines if the machine is `running`, `idle`, `ready` (finished and waiting), or `off`.
3. **Web Dashboard (`templates/index.html`)**: Displays the live status of all machines via Server-Sent Events (SSE). It shows time remaining, machine availability, and the phone number of the person using it.
4. **ESP32 Keypad (`ESP32_keypad_NodeMCU_30.ino`)**: Allows users to type their 10-digit phone number to "register" for the machine they just started.
5. **Tkinter Interface (`Interface.py`)**: A desktop UI that simulates the physical washing machine panel for testing and debugging purposes.

---

## Project Structure
- `receiver.py` : Main Flask server.
- `cv_processor.py` : OpenCV logic for detecting the 7-segment display and digits.
- `Interface.py` : Tkinter GUI simulating the machine panel.
- `templates/index.html` : The web dashboard frontend.
- `arduino_code/` : Contains the C++ code for the ESP32-CAM and ESP32 Keypad.

---

## Prerequisites

**Software:**
- Python 3.8+
- Arduino IDE (with ESP32 Board Manager installed)

**Hardware:**
- 2x ESP32 (One standard, one ESP32-CAM module)
- 4x4 Matrix Keypad
- Washing machine with a green 7-segment display

---

## How to Run the Project

### 1. Install Python Dependencies
Clone this repository and install the required libraries:
```bash
git clone https://github.com/YourUsername/Smart-Laundry-Monitor.git
cd Smart-Laundry-Monitor
pip install -r requirements.txt
```
### 2. Configure Wi-Fi and Server IP on the ESP32 Nodes
Update `ssid`, `password`, and your laptop's IPv4 address (`YOUR_LAPTOP_IP`) in both ESP32 sketches before flashing:
* Keypad/registration node: set `serverURL` to `http://YOUR_LAPTOP_IP:5000/api/register`
* ESP32-CAM node: set `serverUrl` to `http://YOUR_LAPTOP_IP:5000/upload`

Ensure your laptop and both ESP32 boards connect to the same Wi-Fi network, then flash both sketches via Arduino IDE.

### 3. Run the Flask Receiver Server
Start the backend server from the project directory so it listens on port `5000` across your local network:

```bash
python receiver.py
```
### 4. Open the Dashboard on Localhost
Open a browser on your laptop and go to:

```text
http://localhost:5000
