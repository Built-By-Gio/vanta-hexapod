// Runs on VANTA's MAIN ESP32 (the one with the servo boards), just for this test.
// Shows what the camera board sends over the UART wire, and answers back.
// Re-upload vanta_hexapod_pad afterwards to get the robot back.
#define LINK_RX 18   // camera GPIO43 (TX) plugs in here
#define LINK_TX 17   // camera GPIO44 (RX) plugs in here

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial1.begin(115200, SERIAL_8N1, LINK_RX, LINK_TX);
  Serial.println("\nMain ESP32 link test. Waiting for the camera...");
}

void loop() {
  if (Serial1.available()) {
    String line = Serial1.readStringUntil('\n');
    Serial.print("From camera: ");
    Serial.println(line);
    Serial1.println("PONG from main");
  }
}
