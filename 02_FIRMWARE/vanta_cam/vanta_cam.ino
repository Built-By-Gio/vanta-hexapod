// VANTA camera board (Waveshare ESP32-S3-CAM, OV5640).
// Streams to the phone over the hotspot and serves the VANTA page at http://<ip>/vanta.
// The page does the seeing (MediaPipe + our posture model); this board passes its commands
// to the main ESP32 over the UART wire and remembers what the robot says back.
// Tools: ESP32S3 Dev Module, PSRAM OPI PSRAM, Flash 16MB, USB CDC On Boot Enabled.
#include "esp_camera.h"
#include <WiFi.h>
#include <Wire.h>
#include "board_config.h"
#include "io_extension.h"

const char *ssid = "YOUR_WIFI";
const char *password = "YOUR_PASSWORD";

#define LINK_TX 43   // -> main ESP32 GPIO18
#define LINK_RX 44   // <- main ESP32 GPIO17

void startCameraServer();

char robotMode[16] = "OFF";
char robotLast[32] = "";
String linkBuf;

void linkSend(const char *line) {
  Serial1.println(line);
  if (!strcmp(line, "OK")) robotLast[0] = 0;   // alert cleared on the phone
  if (line[0] != 'T') Serial.printf("-> robot: %s\n", line);   // T lines come 5x a second, too many to print
}

void linkState(char *out, size_t n) {
  snprintf(out, n, "{\"mode\":\"%s\",\"last\":\"%s\"}", robotMode, robotLast);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\nVANTA camera");
  Serial1.begin(115200, SERIAL_8N1, LINK_RX, LINK_TX);

  DEV_I2C_Init();
  IO_EXTENSION_Init();
  IO_EXTENSION_Output(IO_EXTENSION_IO_6, 1);   // camera on, same as Waveshare's example
  delay(100);

  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.frame_size = FRAMESIZE_VGA;   // 640x480: enough for pose, small enough to send ~10 times a second
  config.pixel_format = PIXFORMAT_JPEG;
  config.grab_mode = CAMERA_GRAB_LATEST;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 2;
  if (!psramFound()) {
    Serial.println("No PSRAM (Tools > PSRAM should be OPI PSRAM). Using QVGA.");
    config.frame_size = FRAMESIZE_QVGA;
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
    config.fb_count = 1;
  }
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) Serial.printf("CAMERA FAILED 0x%x: check the ribbon and its latch\n", err);
  else Serial.printf("Camera OK, sensor 0x%x\n", esp_camera_sensor_get()->id.PID);

  WiFi.begin(ssid, password);
  WiFi.setSleep(false);
  Serial.print("Joining hotspot");
  for (int i = 0; WiFi.status() != WL_CONNECTED && i < 60; i++) { delay(500); Serial.print("."); }
  Serial.println();
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WIFI FAILED: iPhone Personal Hotspot > Maximize Compatibility ON, keep that screen open, press RST");
    return;
  }
  startCameraServer();
  Serial.print("Open on your phone: http://");
  Serial.print(WiFi.localIP());
  Serial.println("/vanta");
}

void loop() {
  // lines from the main ESP32: "MODE FOLLOW", "FOUND", ...
  while (Serial1.available()) {
    char c = Serial1.read();
    if (c == '\r') continue;
    if (c != '\n') { if (linkBuf.length() < 60) linkBuf += c; continue; }
    Serial.printf("<- robot: %s\n", linkBuf.c_str());
    if (linkBuf.startsWith("MODE ")) strlcpy(robotMode, linkBuf.c_str() + 5, sizeof(robotMode));
    else strlcpy(robotLast, linkBuf.c_str(), sizeof(robotLast));
    linkBuf = "";
  }
  if (WiFi.status() != WL_CONNECTED) { WiFi.reconnect(); delay(2000); }
  delay(5);
}
