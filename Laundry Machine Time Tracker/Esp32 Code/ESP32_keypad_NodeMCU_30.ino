
#include <WiFi.h>
#include <HTTPClient.h>
#include <Keypad.h>

// ---------------- Wi-Fi SETTINGS ----------------
const char* ssid = "YOUR_WIFI_NAME";
const char* password = "YOUR_WIFI_PASSWORD";

// Laptop Flask server endpoint
const char* serverURL = "http://YOUR_LAPTOP_IP:5000/api/register";

// ---------------- KEYPAD SETTINGS ----------------
const byte ROWS = 4;
const byte COLS = 4;

char keys[ROWS][COLS] = {
  {'1', '2', '3', 'A'},
  {'4', '5', '6', 'B'},
  {'7', '8', '9', 'C'},
  {'*', '0', '#', 'D'}
};

// Existing ESP32 GPIO connections
byte rowPins[ROWS] = {12, 14, 27, 26};
byte colPins[COLS] = {25, 33, 32, 23};

Keypad keypad = Keypad(
  makeKeymap(keys),
  rowPins,
  colPins,
  ROWS,
  COLS
);

// ---------------- INPUT STORAGE ----------------
String input = "";
String submittedInput = "";

unsigned long lastReconnectAttempt = 0;

// ---------------- SEND NUMBER TO FLASK ----------------
bool sendNumberToFlask(String phone) {

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Wi-Fi disconnected. Cannot submit.");
    return false;
  }

  HTTPClient http;

  http.begin(serverURL);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(5000);

  // Flask expects: {"phone": "1234567890"}
  String payload = "{\"phone\":\"" + phone + "\"}";

  Serial.println("Sending number to Flask...");

  int httpResponseCode = http.POST(payload);

  if (httpResponseCode == 200) {
    Serial.println("Registration successful!");
    http.end();
    return true;
  }

  Serial.print("Registration failed. HTTP code: ");
  Serial.println(httpResponseCode);

  if (httpResponseCode > 0) {
    Serial.println(http.getString());
  }

  http.end();
  return false;
}

// ---------------- SETUP ----------------
void setup() {

  Serial.begin(115200);

  keypad.setDebounceTime(50);
  keypad.setHoldTime(500);

  WiFi.setAutoReconnect(true);
  WiFi.begin(ssid, password);

  Serial.print("Connecting to Wi-Fi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("Wi-Fi connected!");

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  Serial.println("Enter 10-digit mobile number.");
  Serial.println("* = Clear");
  Serial.println("# = Submit");
}

// ---------------- MAIN LOOP ----------------
void loop() {

  // Reconnect if Wi-Fi disconnects
  if (WiFi.status() != WL_CONNECTED) {

    if (millis() - lastReconnectAttempt > 5000) {
      lastReconnectAttempt = millis();
      WiFi.reconnect();
      Serial.println("Attempting Wi-Fi reconnection...");
    }
  }

  char key = keypad.getKey();

  if (key == NO_KEY) {
    return;
  }

  // CLEAR INPUT
  if (key == '*') {

    input = "";

    Serial.println("Input cleared.");
  }

  // SUBMIT INPUT
  else if (key == '#') {

    if (input.length() == 10) {

      Serial.println("Submitting 10-digit number...");

      if (sendNumberToFlask(input)) {
        submittedInput = input;
        input = "";
        Serial.println("Number accepted by Flask.");
      } else {
        Serial.println("Submission unsuccessful.");
        Serial.println("Number retained. Press # to retry.");
      }

    } else {

      Serial.print("Enter exactly 10 digits. Current count: ");
      Serial.println(input.length());
    }
  }

  // ACCEPT ONLY NUMBERS 0–9
  else if (key >= '0' && key <= '9') {

    if (input.length() < 10) {
      input += key;

      Serial.print("Digits entered: ");
      Serial.println(input.length());
    } else {
      Serial.println("Maximum 10 digits reached.");
    }
  }

  // IGNORE A, B, C, D
}
