#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
#include <ArduinoJson.h>
#include "config.h"

DHT dht(PIN_DHT, DHT11);

// Variables de estado de proximidad y conteo
bool puertaOcupada = false;
unsigned long inicioDeteccion = 0;
unsigned long inicioDespejado = 0;

// Temporizadores no bloqueantes
unsigned long ultimoEnvioTelemetria = 0;
unsigned long ultimaConsultaEstado = 0;

float medirDistanciaCm() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  long duracion = pulseIn(PIN_ECHO, HIGH, 25000); // Timeout 25 ms (~4.3 m)
  if (duracion == 0) return -1.0;
  return (duracion * 0.0343) / 2.0;
}

void enviarEventoEntrada(float distancia) {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(String(SERVER_URL) + "/api/esp32/event");
  http.addHeader("Content-Type", "application/json");

  JsonDocument doc;
  doc["distancia_cm"] = round(distancia * 10.0) / 10.0;
  String payload;
  serializeJson(doc, payload);

  int code = http.POST(payload);
  Serial.printf("[EVENTO] Entrada registrada (%.1f cm) -> HTTP %d\n", distancia, code);
  http.end();
}

void enviarTelemetria() {
  if (WiFi.status() != WL_CONNECTED) return;
  float temp = dht.readTemperature();
  if (isnan(temp)) {
    Serial.println("[DHT11] Error leyendo temperatura");
    return;
  }

  HTTPClient http;
  http.begin(String(SERVER_URL) + "/api/esp32/telemetry");
  http.addHeader("Content-Type", "application/json");

  JsonDocument doc;
  doc["temperatura"] = temp;
  doc["presencia"] = puertaOcupada;
  String payload;
  serializeJson(doc, payload);

  http.POST(payload);
  Serial.printf("[TELEMETRIA] Temp: %.1f C | Presencia: %d\n", temp, puertaOcupada);
  http.end();
}

void sincronizarActuadores() {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(String(SERVER_URL) + "/api/esp32/state");
  int code = http.GET();

  if (code == 200) {
    JsonDocument doc;
    DeserializationError err = deserializeJson(doc, http.getString());
    if (!err) {
      bool hab1 = doc["habitacion_1"] | false;
      digitalWrite(PIN_ROOM1, hab1 ? HIGH : LOW);
    }
  }
  http.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_ROOM1, OUTPUT);
  digitalWrite(PIN_ROOM1, LOW);
  dht.begin();

  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Conectando a Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
  }
  Serial.printf("\nConectado. IP ESP32: %s\n", WiFi.localIP().toString().c_str());
}

void loop() {
  unsigned long ahora = millis();

  // 1. Detección de proximidad y conteo con histéresis
  float dist = medirDistanciaCm();
  if (dist > 0 && dist < 45.0) {
    inicioDespejado = 0;
    if (!puertaOcupada) {
      if (inicioDeteccion == 0) inicioDeteccion = ahora;
      if (ahora - inicioDeteccion >= 150) {
        puertaOcupada = true;
        enviarEventoEntrada(dist);
      }
    }
  } else if (dist >= 60.0 || dist < 0) {
    inicioDeteccion = 0;
    if (puertaOcupada) {
      if (inicioDespejado == 0) inicioDespejado = ahora;
      if (ahora - inicioDespejado >= 1000) {
        puertaOcupada = false;
      }
    }
  }

  // 2. Consultar estado de la luz cada 500 ms
  if (ahora - ultimaConsultaEstado >= 500) {
    ultimaConsultaEstado = ahora;
    sincronizarActuadores();
  }

  // 3. Enviar temperatura cada 3000 ms
  if (ahora - ultimoEnvioTelemetria >= 3000) {
    ultimoEnvioTelemetria = ahora;
    enviarTelemetria();
  }

  delay(50);
}