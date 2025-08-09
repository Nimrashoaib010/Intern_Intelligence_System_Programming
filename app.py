# app.py
import streamlit as st
import time
import os
import shutil
import threading
import pyminizip
import psutil
import pandas as pd
from datetime import datetime

# ================== Utility ==================
def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ================== Monitoring ==================
def get_cpu_usage():
    return psutil.cpu_percent(interval=1)

def get_memory_usage():
    return psutil.virtual_memory().percent

def get_disk_usage():
    return psutil.disk_usage('/').percent

def get_network_usage():
    net = psutil.net_io_counters()
    return net.bytes_sent, net.bytes_recv

# ================== Backup ==================
def create_backup(source_folder, backup_folder):
    if not os.path.exists(source_folder):
        return "❌ Source folder not found!"
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest_path = os.path.join(backup_folder, f"backup_{timestamp}")
    try:
        shutil.copytree(source_folder, dest_path)
        return f"✅ Backup successful: {dest_path}"
    except Exception as e:
        return f"❌ Backup failed: {e}"

def secure_backup(source_folder, backup_folder, password):
    if not os.path.exists(source_folder):
        return "❌ Source folder not found!"
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    zip_name = os.path.join(backup_folder, f"secure_backup_{timestamp}.zip")
    try:
        pyminizip.compress_multiple(
            [os.path.join(source_folder, f) for f in os.listdir(source_folder)],
            [],
            zip_name,
            password,
            5
        )
        return f"🔐 Secure backup created: {zip_name}"
    except Exception as e:
        return f"❌ Secure backup failed: {e}"

# ================== Auto Backup ==================
running = False
def start_auto_backup(source, backup, interval_minutes, secure=False, password="", log_func=None):
    def auto_loop():
        global running
        while running:
            if secure and password:
                result = secure_backup(source, backup, password)
            else:
                result = create_backup(source, backup)
            if log_func:
                log_func(result)
            time.sleep(interval_minutes * 60)
    thread = threading.Thread(target=auto_loop)
    thread.daemon = True
    thread.start()

# ================== Streamlit UI ==================
st.set_page_config(page_title="System Monitor & Auto Backup", layout="wide")

st.title("🛡️ System Monitor & Auto Backup Tool")
st.write("📊 Real-time system monitoring & 📁 secure automated file backups")

st.sidebar.header("🔧 Settings")
source_folder = st.sidebar.text_input("📂 Source Folder Path")
backup_folder = st.sidebar.text_input("💾 Backup Folder Path")

use_secure = st.sidebar.checkbox("🔐 Enable Secure ZIP Backup")
backup_password = ""
if use_secure:
    backup_password = st.sidebar.text_input("Enter ZIP Password", type="password")

auto_backup_enabled = st.sidebar.checkbox("🔁 Enable Auto Backup")
if auto_backup_enabled and source_folder and backup_folder:
    interval = st.sidebar.selectbox("⏱️ Backup Frequency (minutes)", [1, 5, 15, 30, 60])
    if not running:
        running = True
        start_auto_backup(source_folder, backup_folder, interval, use_secure, backup_password,
                          lambda msg: st.sidebar.write(f"🕒 {get_timestamp()}: {msg}"))
        st.sidebar.success(f"Auto backup running every {interval} minutes")
elif not auto_backup_enabled and running:
    running = False
    st.sidebar.warning("🛑 Auto backup stopped")

if st.sidebar.button("🚀 Run Manual Backup"):
    if use_secure and backup_password:
        result = secure_backup(source_folder, backup_folder, backup_password)
    else:
        result = create_backup(source_folder, backup_folder)
    st.success(result)
    st.write(f"🕒 Time: {get_timestamp()}")

# ========== Monitoring Section ==========
st.subheader("📈 Real-Time System Monitoring")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("🧠 CPU Usage", f"{get_cpu_usage()}%")
with col2:
    st.metric("💾 Memory Usage", f"{get_memory_usage()}%")
with col3:
    st.metric("🗂️ Disk Usage", f"{get_disk_usage()}%")

sent, recv = get_network_usage()
st.write(f"📡 Network Sent: `{sent / (1024 * 1024):.2f} MB` | Received: `{recv / (1024 * 1024):.2f} MB`")

# ========== Live Charts ==========
st.subheader("📉 Live CPU & Memory Graph")
cpu_data, mem_data, time_labels = [], [], []
for i in range(10):  # 10 second live chart
    cpu = get_cpu_usage()
    mem = get_memory_usage()
    ts = datetime.now().strftime("%H:%M:%S")
    cpu_data.append(cpu)
    mem_data.append(mem)
    time_labels.append(ts)
    time.sleep(1)

df = pd.DataFrame({'Time': time_labels, 'CPU %': cpu_data, 'Memory %': mem_data}).set_index('Time')
st.line_chart(df)
