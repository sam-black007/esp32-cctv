/*
 * ESP32-S3 CCTV Surveillance System
 * 
 * Features:
 * - Live video streaming via web browser
 * - Motion detection
 * - SMS alerts via Twilio
 * 
 * Author: sam-black007
 * License: MIT
 */

// CONFIGURATION
#define WIFI_SSID "YOUR_WIFI_SSID"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
#define TWILIO_ACCOUNT_SID "YOUR_ACCOUNT_SID"
#define TWILIO_AUTH_TOKEN "YOUR_AUTH_TOKEN"
#define TWILIO_PHONE_NUMBER "+1234567890"
#define USER_PHONE_NUMBER "+918056273107"
#define SMS_COOLDOWN_SECONDS 300
#define MOTION_THRESHOLD 3
#define WEB_SERVER_PORT 80

// Camera pins (ESP32-S3-EYE)
#define PWDN_GPIO_NUM     -1
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM     15
#define SIOD_GPIO_NUM     4
#define SIOC_GPIO_NUM     5
#define Y9_GPIO_NUM       16
#define Y8_GPIO_NUM       17
#define Y7_GPIO_NUM       18
#define Y6_GPIO_NUM       12
#define Y5_GPIO_NUM       10
#define Y4_GPIO_NUM       8
#define Y3_GPIO_NUM       9
#define Y2_GPIO_NUM       11
#define VSYNC_GPIO_NUM    6
#define HREF_GPIO_NUM     7
#define PCLK_GPIO_NUM     13

#include <WiFi.h>
#include <WebServer.h>
#include <esp_camera.h>
#include <HTTPClient.h>

WebServer server(WEB_SERVER_PORT);
unsigned long lastMotionCheck = 0;
unsigned long unknownFrameCount = 0;
unsigned long lastAlertTime = 0;
bool alertSent = false;
camera_fb_t* fb = nullptr;

const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ESP32-S3 CCTV</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', sans-serif; background: linear-gradient(135deg, #0f0f23, #1a1a3e); min-height: 100vh; color: #fff; }
        .header { background: rgba(0,0,0,0.4); padding: 20px; text-align: center; border-bottom: 2px solid #00d4ff; }
        .header h1 { color: #00d4ff; font-size: 2em; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .video-container { background: #000; border-radius: 12px; overflow: hidden; margin-bottom: 20px; }
        .video-container img { width: 100%; max-width: 960px; display: block; margin: 0 auto; }
        .controls { display: flex; gap: 15px; justify-content: center; flex-wrap: wrap; margin-bottom: 20px; }
        .btn { padding: 12px 28px; border: none; border-radius: 25px; cursor: pointer; font-size: 14px; font-weight: 600; transition: all 0.3s; }
        .btn-stream { background: linear-gradient(135deg, #667eea, #764ba2); color: #fff; }
        .btn-capture { background: linear-gradient(135deg, #11998e, #38ef7d); color: #fff; }
        .btn-alert { background: linear-gradient(135deg, #eb3349, #f45c43); color: #fff; }
        .btn:hover { transform: translateY(-2px); }
        .status-panel { background: rgba(255,255,255,0.05); border-radius: 12px; padding: 25px; }
        .status-panel h3 { color: #00d4ff; margin-bottom: 20px; }
        .status-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; }
        .status-item { background: rgba(0,0,0,0.3); padding: 20px; border-radius: 10px; text-align: center; }
        .status-item .label { font-size: 12px; color: #888; }
        .status-item .value { font-size: 1.4em; font-weight: bold; color: #00d4ff; margin-top: 5px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>ESP32-S3 CCTV Surveillance</h1>
    </div>
    <div class="container">
        <div class="video-container">
            <img id="stream" src="/stream" alt="Live Stream">
        </div>
        <div class="controls">
            <button class="btn btn-stream" onclick="window.open('/stream','_blank')">Full Screen</button>
            <button class="btn btn-capture" onclick="window.open('/capture','_blank')">Capture</button>
            <button class="btn btn-alert" onclick="testAlert()">Test Alert</button>
        </div>
        <div class="status-panel">
            <h3>System Status</h3>
            <div class="status-grid">
                <div class="status-item"><div class="label">WiFi</div><div class="value" id="wifi">...</div></div>
                <div class="status-item"><div class="label">IP</div><div class="value" id="ip">...</div></div>
                <div class="status-item"><div class="label">Signal</div><div class="value" id="rssi">...</div></div>
                <div class="status-item"><div class="label">Uptime</div><div class="value" id="uptime">...</div></div>
            </div>
        </div>
    </div>
    <script>
        function updateStatus() { fetch('/status').then(r=>r.json()).then(d=>{ document.getElementById('wifi').textContent=d.wifi?'Connected':'Disconnected'; document.getElementById('ip').textContent=d.ip; document.getElementById('rssi').textContent=d.rssi+' dBm'; document.getElementById('uptime').textContent=d.uptime; }); }
        function testAlert() { fetch('/testalert').then(r=>r.json()).then(d=>alert(d.success?'Alert sent!':'Failed')); }
        document.getElementById('stream').onerror=function(){this.src='/stream?t='+Date.now();};
        setInterval(updateStatus,3000); updateStatus();
    </script>
</body>
</html>
)rawliteral";

bool initCamera() {
    camera_config_t config;
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;
    config.pin_d0 = Y2_GPIO_NUM; config.pin_d1 = Y3_GPIO_NUM;
    config.pin_d2 = Y4_GPIO_NUM; config.pin_d3 = Y5_GPIO_NUM;
    config.pin_d4 = Y6_GPIO_NUM; config.pin_d5 = Y7_GPIO_NUM;
    config.pin_d6 = Y8_GPIO_NUM; config.pin_d7 = Y9_GPIO_NUM;
    config.pin_xclk = XCLK_GPIO_NUM; config.pin_pclk = PCLK_GPIO_NUM;
    config.pin_vsync = VSYNC_GPIO_NUM; config.pin_href = HREF_GPIO_NUM;
    config.pin_sscb_sda = SIOD_GPIO_NUM; config.pin_sscb_scl = SIOC_GPIO_NUM;
    config.pin_pwdn = PWDN_GPIO_NUM; config.pin_reset = RESET_GPIO_NUM;
    config.xclk_freq_hz = 20000000;
    config.frame_size = FRAMESIZE_SVGA;
    config.pixel_format = PIXFORMAT_JPEG;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.jpeg_quality = 12;
    config.fb_count = 2;
    
    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) { Serial.printf("Camera init failed: 0x%x\n", err); return false; }
    return true;
}

void handleRoot() { server.send_P(200, "text/html", INDEX_HTML); }

void handleStream() {
    WiFiClient client = server.client();
    client.print("HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=frame\r\n\r\n");
    while (client.connected()) {
        fb = esp_camera_fb_get();
        if (!fb) break;
        String h = "--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + String(fb->len) + "\r\n\r\n";
        client.print(h); client.write(fb->buf, fb->len); client.print("\r\n");
        esp_camera_fb_return(fb);
        delay(50);
    }
}

void handleCapture() {
    fb = esp_camera_fb_get();
    if (!fb) { server.send(500, "text/plain", "Capture failed"); return; }
    server.sendHeader("Content-Disposition", "inline; filename=capture.jpg");
    server.send_P(200, "image/jpeg", (const char*)fb->buf, fb->len);
    esp_camera_fb_return(fb);
}

void handleStatus() {
    String s = "{\"wifi\":" + String(WiFi.status()==WL_CONNECTED) + ",\"ip\":\"" + WiFi.localIP().toString() + "\",\"rssi\":" + WiFi.RSSI() + ",\"uptime\":\"" + String(millis()/1000) + "s\"}";
    server.send(200, "application/json", s);
}

void handleTestAlert() {
    if ((millis()-lastAlertTime) < (SMS_COOLDOWN_SECONDS*1000)) { server.send(200,"application/json","{\"success\":false}"); return; }
    HTTPClient http;
    http.begin("https://api.twilio.com/2010-04-01/Accounts/" + String(TWILIO_ACCOUNT_SID) + "/Messages.json");
    http.setAuthorization(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN);
    http.addHeader("Content-Type", "application/x-www-form-urlencoded");
    int code = http.POST("To=" + String(USER_PHONE_NUMBER) + "&From=" + String(TWILIO_PHONE_NUMBER) + "&Body=ESP32-CCTV Test Alert!");
    http.end();
    if (code == 201) { lastAlertTime = millis(); server.send(200,"application/json","{\"success\":true}"); }
    else server.send(200,"application/json","{\"success\":false}");
}

void checkMotion() {
    if (millis()-lastMotionCheck < 500) return;
    lastMotionCheck = millis();
    fb = esp_camera_fb_get();
    if (!fb) return;
    uint32_t sum = 0;
    for (size_t i=0; i<fb->len && i<5000; i+=50) sum += fb->buf[i];
    uint8_t avg = sum/(fb->len/50);
    if (avg < 40 || avg > 200) {
        unknownFrameCount++;
        if (unknownFrameCount >= MOTION_THRESHOLD && !alertSent && (millis()-lastAlertTime) > (SMS_COOLDOWN_SECONDS*1000)) {
            HTTPClient http;
            http.begin("https://api.twilio.com/2010-04-01/Accounts/" + String(TWILIO_ACCOUNT_SID) + "/Messages.json");
            http.setAuthorization(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN);
            http.addHeader("Content-Type", "application/x-www-form-urlencoded");
            String msg = "SECURITY ALERT! Motion detected by ESP32-CCTV at " + WiFi.localIP().toString();
            if (http.POST("To=" + String(USER_PHONE_NUMBER) + "&From=" + String(TWILIO_PHONE_NUMBER) + "&Body=" + urlencode(msg)) == 201) {
                lastAlertTime = millis(); alertSent = true;
            }
            http.end();
        }
    } else { if (unknownFrameCount > 0) unknownFrameCount--; if (unknownFrameCount==0) alertSent=false; }
    esp_camera_fb_return(fb);
}

String urlencode(String s) {
    String r="";
    for(int i=0;i<s.length();i++){char c=s.charAt(i);if(isalnum(c)||c=='-'||c=='_'||c=='.'||c=='~')r+=c;else{r+='%';r+=String((c>>4),HEX);r+=String((c&0x0F),HEX);}}return r;
}

void setup() {
    Serial.begin(115200);
    Serial.println("ESP32-S3 CCTV Starting...");
    if (!initCamera()) { Serial.println("Camera FAILED!"); while(1) delay(1000); }
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
    Serial.println("\nWiFi: " + WiFi.localIP().toString());
    server.on("/", handleRoot); server.on("/stream", handleStream); server.on("/capture", handleCapture);
    server.on("/status", handleStatus); server.on("/testalert", handleTestAlert);
    server.begin();
    Serial.println("Server started!");
}

void loop() {
    server.handleClient();
    checkMotion();
    delay(10);
}
