"""
Proyek Mini IoT - Simulasi perangkat (pengganti ESP32)

Fungsi:
1. Publish suhu (simulasi DHT22) setiap 3 detik
2. Terima perintah relay "ON"/"OFF"  -> kontrol GPIO 26
3. Terima nilai PWM 0-255            -> kecerahan LED di GPIO 2
"""
import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
NPM = "2410010456"  

MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_CLIENT_ID = f"PythonDevice-{NPM}"

TOPIC_SUHU = f"iot/{NPM}/sensor/suhu"
TOPIC_RELAY = f"iot/{NPM}/aktuator/relay"
TOPIC_PWM = f"iot/{NPM}/aktuator/pwm"

INTERVAL_PUBLISH = 3  # detik

PIN_RELAY = 26  # GPIO relay
PIN_LED = 2     # GPIO LED (PWM)

# ================= STATE GLOBAL =================
relay_state = "OFF"
pwm_value = 0


# ================= AKTUATOR (SIMULASI GPIO) =================
def set_relay(state):
    """Kendalikan GPIO 26. Di perangkat asli: GPIO.output(PIN_RELAY, ...)"""
    global relay_state
    relay_state = state
    level = "HIGH" if state == "ON" else "LOW"
    print(f"[RELAY] GPIO {PIN_RELAY} -> {level} (relay {state})")


def set_pwm(value):
    """Kendalikan kecerahan LED di GPIO 2. Di perangkat asli: pwm.ChangeDutyCycle(...)"""
    global pwm_value
    pwm_value = value
    persen = round(value / 255 * 100)
    bar = "#" * (value // 16)
    print(f"[PWM] GPIO {PIN_LED} -> {value}/255 ({persen}%) [{bar:<16}]")


# ================= CALLBACK MQTT =================
def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        print("[MQTT] Terhubung ke broker")
        client.subscribe(TOPIC_RELAY, qos=0)
        client.subscribe(TOPIC_PWM, qos=0)
        print(f"[MQTT] Subscribe: {TOPIC_RELAY}")
        print(f"[MQTT] Subscribe: {TOPIC_PWM}")
    else:
        print(f"[MQTT] Gagal terhubung, kode: {reason_code}")


def on_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic == TOPIC_RELAY:
        cmd = payload.upper()
        if cmd == "ON":
            set_relay("ON")
        elif cmd == "OFF":
            set_relay("OFF")
        else:
            print(f"[RELAY] Perintah tidak dikenal: {payload}")

    elif msg.topic == TOPIC_PWM:
        try:
            value = int(float(payload))
        except ValueError:
            print(f"[PWM] Nilai tidak valid: {payload}")
            return
        value = max(0, min(255, value))  # batasi 0-255
        set_pwm(value)


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties=None):
    print(f"[MQTT] Terputus (kode: {reason_code}). Mencoba reconnect...")


# ================= SENSOR =================
def baca_suhu():
    """Simulasi DHT22: suhu acak sekitar 27 C.
    Untuk DHT22 asli di Raspberry Pi, ganti dengan Adafruit_DHT.read_retry()."""
    return round(27.0 + random.uniform(-1.5, 1.5), 2)


def publish_loop(client):
    """Publish suhu tiap 3 detik di thread terpisah."""
    while True:
        try:
            suhu = baca_suhu()
            if suhu is not None:
                client.publish(TOPIC_SUHU, str(suhu), qos=0)
                print(f"[SENSOR] Publish suhu: {TOPIC_SUHU} -> {suhu} °C")
        except Exception as e:
            print(f"[SENSOR] Error: {e}")
        time.sleep(INTERVAL_PUBLISH)


# ================= MAIN =================
def main():
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=MQTT_CLIENT_ID,
        protocol=mqtt.MQTTv311,
    )
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()
    time.sleep(1)

    # Kondisi awal aktuator
    set_relay("OFF")
    set_pwm(0)

    threading.Thread(target=publish_loop, args=(client,), daemon=True).start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()