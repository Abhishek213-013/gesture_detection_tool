import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import time
import csv
import os
from datetime import datetime
import numpy as np


# ===============================
# Fake ESP32 Simulator
# ===============================

class FakeESP32:

    def __init__(self, port="COM6", baudrate=9600):
        self.port = port
        self.baudrate = baudrate
        self.running = False
        self.thread = None
        self.ser = None

    def start(self):

        if self.running:
            return

        try:
            self.ser = serial.Serial(self.port, self.baudrate)
            self.running = True

            self.thread = threading.Thread(target=self.send_data, daemon=True)
            self.thread.start()

            print(f"Fake ESP32 started on {self.port}")

        except Exception as e:
            print("Simulator error:", e)

    def stop(self):

        self.running = False

        if self.ser:
            try:
                self.ser.close()
            except:
                pass

        print("Fake ESP32 stopped")

    def send_data(self):

        while self.running:

            try:

                ax = np.random.uniform(-2,2)
                ay = np.random.uniform(-2,2)
                az = np.random.uniform(-2,2)

                gx = np.random.uniform(-250,250)
                gy = np.random.uniform(-250,250)
                gz = np.random.uniform(-250,250)

                line = f"{ax:.2f},{ay:.2f},{az:.2f},{gx:.2f},{gy:.2f},{gz:.2f}\n"

                self.ser.write(line.encode())

                time.sleep(0.05)

            except:
                break


# ===============================
# Gesture Recorder UI
# ===============================

class GestureRecorder:

    def __init__(self, root):

        self.root = root
        self.root.title("Gesture Recording Tool")
        self.root.geometry("650x580")

        self.serial_port = None
        self.is_connected = False
        self.is_recording = False
        self.recording_data = []

        self.gesture_name = ""
        self.recording_duration = 5
        self.countdown_time = 5

        self.base_dir = "gesture_data"

        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)

        # Fake ESP32 simulator
        self.simulator = FakeESP32()

        self.setup_ui()
        self.update_port_list()


    # ===============================
    # UI Setup
    # ===============================

    def setup_ui(self):

        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        ttk.Label(main_frame, text="Serial Port:").grid(row=0, column=0, sticky=tk.W)

        self.port_var = tk.StringVar()

        self.port_combo = ttk.Combobox(main_frame, textvariable=self.port_var, width=25)
        self.port_combo.grid(row=0, column=1)

        ttk.Button(main_frame, text="Refresh", command=self.update_port_list).grid(row=0, column=2)
        ttk.Button(main_frame, text="Connect", command=self.connect_serial).grid(row=0, column=3)

        ttk.Label(main_frame, text="Gesture Name:").grid(row=1, column=0, sticky=tk.W)

        self.gesture_name_var = tk.StringVar()

        ttk.Entry(main_frame, textvariable=self.gesture_name_var, width=40).grid(row=1, column=1, columnspan=3)

        ttk.Label(main_frame, text="Recording Duration (seconds):").grid(row=2, column=0)

        self.duration_var = tk.StringVar(value="5")
        ttk.Entry(main_frame, textvariable=self.duration_var, width=10).grid(row=2, column=1)

        ttk.Label(main_frame, text="Countdown (seconds):").grid(row=3, column=0)

        self.countdown_var = tk.StringVar(value="5")
        ttk.Entry(main_frame, textvariable=self.countdown_var, width=10).grid(row=3, column=1)

        self.status_text = tk.Text(main_frame, height=5, width=70, state='disabled')
        self.status_text.grid(row=4, column=0, columnspan=4, pady=10)

        self.countdown_label = ttk.Label(main_frame, text="", font=("Arial", 24))
        self.countdown_label.grid(row=5, column=0, columnspan=4, pady=10)

        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=4, pady=10)

        self.start_button = ttk.Button(button_frame, text="Start Recording", command=self.start_recording, state='disabled')
        self.start_button.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="Stop Recording", command=self.stop_recording).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="View Gestures", command=self.view_gestures).pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="Start Fake ESP32", command=self.start_simulator).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Stop Fake ESP32", command=self.stop_simulator).pack(side=tk.LEFT, padx=5)

        self.connection_label = ttk.Label(main_frame, text="Status: Not Connected", foreground="red")
        self.connection_label.grid(row=7, column=0, columnspan=4)


    # ===============================
    # Serial Port Handling
    # ===============================

    def update_port_list(self):

        ports = serial.tools.list_ports.comports()
        port_list = [port.device for port in ports]

        self.port_combo['values'] = port_list

        if port_list:
            self.port_combo.set(port_list[0])


    def connect_serial(self):

        if not self.is_connected:

            try:

                port = self.port_var.get()
                self.serial_port = serial.Serial(port, 9600, timeout=1)

                self.is_connected = True

                self.connection_label.config(text=f"Connected to {port}", foreground="green")
                self.start_button.config(state='normal')

                self.update_status(f"Connected to {port}")

                self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
                self.reading_thread.start()

            except Exception as e:

                messagebox.showerror("Connection Error", str(e))

        else:

            if self.serial_port:
                self.serial_port.close()

            self.is_connected = False
            self.connection_label.config(text="Not Connected", foreground="red")
            self.start_button.config(state='disabled')


    # ===============================
    # Serial Reading
    # ===============================

    def read_serial_data(self):

        while self.is_connected:

            try:

                if self.serial_port.in_waiting:

                    line = self.serial_port.readline().decode().strip()

                    if line and self.is_recording:

                        values = [float(x) for x in line.split(',')]

                        timestamp = time.time()

                        self.recording_data.append([timestamp] + values)

            except:
                pass


    # ===============================
    # Recording
    # ===============================

    def start_recording(self):

        if not self.is_connected:
            messagebox.showwarning("Warning", "Connect serial first")
            return

        self.gesture_name = self.gesture_name_var.get().strip()

        if not self.gesture_name:
            messagebox.showwarning("Warning", "Enter gesture name")
            return

        self.recording_duration = float(self.duration_var.get())
        self.countdown_time = float(self.countdown_var.get())

        self.start_button.config(state='disabled')

        threading.Thread(target=self.countdown_and_record, daemon=True).start()


    def countdown_and_record(self):

        for i in range(int(self.countdown_time),0,-1):

            self.root.after(0,self.update_countdown,i)
            time.sleep(1)

        self.root.after(0,self.update_countdown,"RECORDING")

        self.is_recording=True
        self.recording_data=[]

        time.sleep(self.recording_duration)

        self.is_recording=False

        self.root.after(0,self.save_recording)
        self.root.after(0,self.update_countdown,"")
        self.root.after(0,self.start_button.config,{'state':'normal'})


    def stop_recording(self):

        self.is_recording=False
        self.update_status("Recording stopped")


    # ===============================
    # Save CSV
    # ===============================

    def save_recording(self):

        if not self.recording_data:
            self.update_status("No data recorded")
            return

        gesture_folder=os.path.join(self.base_dir,self.gesture_name)

        if not os.path.exists(gesture_folder):
            os.makedirs(gesture_folder)

        timestamp=datetime.now().strftime("%Y%m%d_%H%M%S")

        filename=f"{self.gesture_name}_{timestamp}.csv"
        filepath=os.path.join(gesture_folder,filename)

        with open(filepath,'w',newline='') as csvfile:

            writer=csv.writer(csvfile)

            writer.writerow([
                "timestamp",
                "accel_x","accel_y","accel_z",
                "gyro_x","gyro_y","gyro_z"
            ])

            writer.writerows(self.recording_data)

        self.update_status(f"Saved → {filepath}")
        self.update_status(f"Samples: {len(self.recording_data)}")


    # ===============================
    # View Gestures
    # ===============================

    def view_gestures(self):

        view=tk.Toplevel(self.root)
        view.title("Gestures")

        gestures=[d for d in os.listdir(self.base_dir)
        if os.path.isdir(os.path.join(self.base_dir,d))]

        text=tk.Text(view,width=50,height=20)
        text.pack()

        for g in gestures:
            text.insert(tk.END,g+"\n")


    # ===============================
    # Simulator Control
    # ===============================

    def start_simulator(self):

        self.simulator.start()
        self.update_status("Fake ESP32 started (COM6)")


    def stop_simulator(self):

        self.simulator.stop()
        self.update_status("Fake ESP32 stopped")


    # ===============================
    # UI Helpers
    # ===============================

    def update_countdown(self,val):
        self.countdown_label.config(text=str(val))


    def update_status(self,msg):

        self.status_text.config(state='normal')
        self.status_text.insert(tk.END,f"{datetime.now().strftime('%H:%M:%S')} - {msg}\n")
        self.status_text.see(tk.END)
        self.status_text.config(state='disabled')


    def on_closing(self):

        if self.serial_port:
            self.serial_port.close()

        self.simulator.stop()

        self.root.destroy()


# ===============================
# Run App
# ===============================

if __name__=="__main__":

    root=tk.Tk()

    app=GestureRecorder(root)

    root.protocol("WM_DELETE_WINDOW",app.on_closing)

    root.mainloop()