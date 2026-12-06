import re
import threading
import time
import tkinter as tk
import matplotlib.pyplot as plt
import serial

# Adjust to your ESP32 Bluetooth Serial COM port (e.g., 'COM5' on Windows or '/dev/rfcomm0' on Linux)
SERIAL_PORT = "COM5"
BAUD_RATE = 115200  # Match your ESP32 Serial.begin / SerialBT baud rate (e.g., 115200 or 9600)

ser = None
temperatures = []
fan_status = "OFF"
running = True


def parse_line(line: str):
  """Extract temperature (float), humidity (str/None), and fan state ('ON' / 'OFF')."""
  global fan_status
  temp_val = None
  hum_val = None

  # Match formatted lines like "Temp: 29.4 C | Humidity: 70.0% | Fan: ON"
  temp_match = re.search(r"Temp:\s*([-+]?\d+(?:\.\d+)?)", line, re.IGNORECASE)
  if temp_match:
    temp_val = float(temp_match.group(1))
  else:
    # Fallback for plain numeric temperature lines like "29.4"
    try:
      temp_val = float(line)
    except ValueError:
      temp_val = None

  hum_match = re.search(
      r"Hum(?:idity)?:\s*([-+]?\d+(?:\.\d+)?%?)", line, re.IGNORECASE
  )
  if hum_match:
    hum_text = hum_match.group(1)
    hum_val = hum_text if hum_text.endswith("%") else f"{hum_text}%"

  fan_match = re.search(r"Fan:\s*(ON|OFF)", line, re.IGNORECASE)
  status_match = re.search(r"STATUS:\s*FAN\s+(ON|OFF)", line, re.IGNORECASE)
  if fan_match:
    fan_status = fan_match.group(1).upper()
  elif status_match:
    fan_status = status_match.group(1).upper()

  return temp_val, hum_val, fan_status


def send_command(cmd: str):
  """Send 'FAN ON' or 'FAN OFF' over the serial connection."""
  global fan_status
  if ser and ser.is_open:
    try:
      ser.write((cmd + "\n").encode("utf-8"))
      if cmd == "FAN ON":
        fan_status = "ON"
      elif cmd == "FAN OFF":
        fan_status = "OFF"
      latest_temp = temperatures[-1] if temperatures else None
      update_ui(latest_temp=latest_temp, current_fan=fan_status)
    except serial.SerialException as e:
      err_msg = str(e)
      status_label.config(text=f"Write error: {err_msg}")
  else:
    status_label.config(text=f"Port {SERIAL_PORT} not connected")


def serial_reader_loop():
  """Background thread reading incoming serial data without freezing Tkinter."""
  global ser, running
  try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(1)

    if root.winfo_exists():
      root.after(
          0,
          lambda p=SERIAL_PORT, b=BAUD_RATE: status_label.config(
              text=f"Connected: {p} @ {b} baud"
          ),
      )

    while running:
      if ser and ser.is_open and ser.in_waiting > 0:
        raw = ser.readline().decode("utf-8", errors="ignore").strip()
        if not raw:
          continue

        print(raw)
        temp_val, hum_val, current_fan = parse_line(raw)
        if temp_val is not None:
          temperatures.append(temp_val)

        if root.winfo_exists():
          root.after(
              0,
              lambda t=temp_val, h=hum_val, f=current_fan: update_ui(
                  t, h, f
              ),
          )
  except serial.SerialException as e:
    err_msg = str(e)
    print(f"Serial error: {err_msg}")
    if root.winfo_exists():
      root.after(
          0, lambda msg=err_msg: status_label.config(text=f"Serial error: {msg}")
      )


def update_ui(latest_temp=None, latest_hum=None, current_fan=None):
  """Refresh temperature, humidity, and fan status labels in the window."""
  if latest_temp is not None:
    temp_label.config(text=f"{latest_temp:.1f} °C")
  if latest_hum is not None:
    hum_label.config(text=f"Humidity: {latest_hum}")
  if current_fan is not None:
    if current_fan == "ON":
      fan_label.config(text="FAN: ON", fg="#15803d", bg="#dcfce7")
    else:
      fan_label.config(text="FAN: OFF", fg="#b91c1c", bg="#fee2e2")


def on_close():
  """Stop background thread, close serial port, and exit Tkinter mainloop."""
  global running
  running = False
  root.quit()
  root.destroy()


# --- Build GUI Window ---
root = tk.Tk()
root.title("ESP32 Temperature & Fan Monitor")
root.geometry("400x300")
root.protocol("WM_DELETE_WINDOW", on_close)

tk.Label(
    root, text="Live Temperature", font=("Arial", 12), fg="#4b5563"
).pack(pady=(16, 2))
temp_label = tk.Label(
    root, text="--.- °C", font=("Arial", 32, "bold"), fg="#111827"
)
temp_label.pack()

hum_label = tk.Label(
    root, text="Humidity: --.-%", font=("Arial", 11), fg="#374151"
)
hum_label.pack(pady=(2, 8))

fan_label = tk.Label(
    root,
    text="FAN: OFF",
    font=("Arial", 14, "bold"),
    fg="#b91c1c",
    bg="#fee2e2",
    padx=16,
    pady=6,
)
fan_label.pack(pady=6)

btn_frame = tk.Frame(root)
btn_frame.pack(pady=10)

tk.Button(
    btn_frame,
    text="FAN ON",
    font=("Arial", 11, "bold"),
    bg="#16a34a",
    fg="white",
    width=10,
    command=lambda: send_command("FAN ON"),
).pack(side=tk.LEFT, padx=8)

tk.Button(
    btn_frame,
    text="FAN OFF",
    font=("Arial", 11, "bold"),
    bg="#dc2626",
    fg="white",
    width=10,
    command=lambda: send_command("FAN OFF"),
).pack(side=tk.LEFT, padx=8)

status_label = tk.Label(
    root,
    text=f"Connecting to {SERIAL_PORT} @ {BAUD_RATE} baud...",
    font=("Arial", 9),
    fg="#6b7280",
)
status_label.pack(side=tk.BOTTOM, pady=8)

reader_thread = threading.Thread(target=serial_reader_loop, daemon=True)
reader_thread.start()

try:
  root.mainloop()
except KeyboardInterrupt:
  running = False
finally:
  running = False
  if ser and ser.is_open:
    ser.close()
  if temperatures:
    plt.plot(temperatures, marker="o")
    plt.title("Temperature Monitoring")
    plt.xlabel("Sample")
    plt.ylabel("Temperature (°C)")
    plt.grid(True)
    plt.show()