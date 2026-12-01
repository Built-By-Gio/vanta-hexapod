// VANTA camera test: Waveshare's 02_CameraWebServer with our hotspot + a UART link check.
// Camera pins come from Waveshare's own example (CAMERA_MODEL_ESP_EYE in board_config.h).
// Open Serial Monitor at 115200, then open the http:// address it prints on your phone.
#include "esp_camera.h"
#include <WiFi.h>
#include <Wire.h>
#include "board_config.h"
#include "io_extension.h"

const char *ssid = "YOUR_WIFI";
const char *password = "YOUR_PASSWORD";

// UART plug on the camera board: GPIO43 = TX, GPIO44 = RX -> main ESP32 GPIO18 (RX) / GPIO17 (TX)
#define LINK_TX 43
#define LINK_RX 44

void startCameraServer();
void setupLedFlash();

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\nVANTA camera test");

  Serial1.begin(115200, SERIAL_8N1, LINK_RX, LINK_TX);

  // Waveshare turns the camera on through the board's IO expander (EXIO6) before starting it
  DEV_I2C_Init();
  IO_EXTENSION_Init();
  IO_EXTENSION_Output(IO_EXTENSION_IO_6, 1);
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
  config.frame_size = FRAMESIZE_VGA;
  config.pixel_format = PIXFORMAT_JPEG;
  config.grab_mode = CAMERA_GRAB_LATEST;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 2;

  if (!psramFound()) {
    // PSRAM not turned on in the Tools menu: fall back to Waveshare's small settings
    Serial.println("No PSRAM found (Tools > PSRAM should be OPI PSRAM). Using QVGA.");
    config.frame_size = FRAMESIZE_QVGA;
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
    config.fb_count = 1;
  }

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("CAMERA FAILED, error 0x%x. Check the ribbon is pushed in and the latch is closed.\n", err);
  } else {
    sensor_t *s = esp_camera_sensor_get();
    Serial.printf("Camera OK, sensor PID 0x%x (OV5640 is 0x5640)\n", s->id.PID);
  }

  WiFi.begin(ssid, password);
  WiFi.setSleep(false);
  Serial.print("Joining hotspot ");
  Serial.print(ssid);
  int tries = 0;
  while (WiFi.status() != WL_CONNECTED && tries++ < 60) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WIFI FAILED. On the iPhone: Personal Hotspot > turn on Maximize Compatibility, keep that screen open, then press RST.");
    return;
  }

  if (err == ESP_OK) startCameraServer();
  Serial.print("Open this on your phone: http://");
  Serial.println(WiFi.localIP());
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last > 1000) {
    last = millis();
    Serial1.println("PING from camera");
  }
  if (Serial1.available()) {
    String line = Serial1.readStringUntil('\n');
    Serial.print("From main ESP32: ");
    Serial.println(line);
  }
}
