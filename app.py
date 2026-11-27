"""
Aslii HR Auto-Approval Watcher Service
Web Service & Background Daemon untuk Render.com / Cloud Hosting
"""

import os
import time
import threading
from datetime import datetime, timedelta
import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

# Konfigurasi
DEFAULT_URL = os.getenv("BASE_URL", "https://aslii-dashboard.vercel.app/")
EMAIL = os.getenv("ADMIN_EMAIL", "admin@idrisiyyah.com")
PASSWORD = os.getenv("ADMIN_PASSWORD", "12345678")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "5"))  # Cek setiap 5 detik
COMPANY_ID = os.getenv("COMPANY_ID", "bfeb10d5-0703-4959-93fe-9202e7465c2b")

# State Service
service_stats = {
    "start_time": datetime.now().isoformat(),
    "last_check": None,
    "total_approved": 0,
    "last_approved_info": None,
    "status": "Starting",
    "logs": []
}


def log_message(msg: str):
    timestamp = (datetime.utcnow() + timedelta(hours=7)).strftime("%Y-%m-%d %H:%M:%S WIB")
    formatted = f"[{timestamp}] {msg}"
    print(formatted, flush=True)
    service_stats["logs"].insert(0, formatted)
    if len(service_stats["logs"]) > 50:
        service_stats["logs"].pop()


class AsliiWatcher:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
            "Content-Type": "application/json"
        })
        self.logged_in = False

    def login(self):
        log_message("Mengautentikasi akun admin...")
        try:
            resp = self.session.post(
                f"{DEFAULT_URL}api/auth/login/start",
                json={"email": EMAIL, "password": PASSWORD},
                timeout=15
            )
            if resp.status_code == 200:
                self.session.cookies.set("aslii_active_company", COMPANY_ID, domain="aslii-dashboard.vercel.app")
                self.logged_in = True
                log_message("Autentikasi admin sukses!")
                return True
            else:
                log_message(f"Login gagal. Status HTTP: {resp.status_code}")
                self.logged_in = False
                return False
        except Exception as e:
            log_message(f"Error koneksi login: {e}")
            self.logged_in = False
            return False

    def fetch_pending_attendance(self):
        if not self.logged_in:
            if not self.login():
                return []

        # Ambil bulan aktif saat ini berdasarkan waktu Indonesia (WIB = UTC+7)
        wib_now = datetime.utcnow() + timedelta(hours=7)
        current_month = wib_now.strftime("%Y-%m")
        try:
            resp = self.session.post(
                f"{DEFAULT_URL}api/functions/attendance",
                json={"action": "overview", "month": current_month},
                timeout=15
            )

            # Jika sesi habis (401), login ulang
            if resp.status_code == 401:
                log_message("Sesi kedaluwarsa, melakukan login ulang...")
                if self.login():
                    resp = self.session.post(
                        f"{DEFAULT_URL}api/functions/attendance",
                        json={"action": "overview", "month": current_month},
                        timeout=15
                    )
                else:
                    return []

            if resp.status_code == 200:
                data = resp.json().get("data", {})
                rows = data.get("rows", [])
                
                # Cari data yang belum disetujui (approve adalah False atau belum True)
                pending_rows = []
                for r in rows:
                    approve_val = r.get("approve", None)
                    if approve_val is False or approve_val is None:
                        pending_rows.append(r)
                return pending_rows
            else:
                log_message(f"Gagal mengambil absensi. Status HTTP: {resp.status_code}")
                return []
        except Exception as e:
            log_message(f"Error saat mengambil data absensi: {e}")
            return []

    def approve_attendance(self, item_id: str):
        try:
            resp = self.session.post(
                f"{DEFAULT_URL}api/functions/attendance",
                json={"action": "approve", "id": item_id, "approve": True},
                timeout=10
            )
            return resp.status_code == 200
        except Exception as e:
            log_message(f"Error saat menyetujui ID {item_id}: {e}")
            return False

    def run_cycle(self):
        wib_now = datetime.utcnow() + timedelta(hours=7)
        service_stats["last_check"] = wib_now.strftime("%Y-%m-%d %H:%M:%S WIB")
        pending_list = self.fetch_pending_attendance()
        
        if pending_list:
            log_message(f"🚨 Terdeteksi {len(pending_list)} data kehadiran pending baru!")
            for item in pending_list:
                item_id = item.get("id")
                tanggal = item.get("tanggal", "-")
                jam = item.get("jam_masuk", "-")
                tipe = item.get("jenis_absen", "-")
                user_name = item.get("user_roles", {}).get("username", "Karyawan")
                
                log_message(f"Memproses approval: {user_name} ({tanggal} {jam} [{tipe}]) ...")
                success = self.approve_attendance(item_id)
                if success:
                    service_stats["total_approved"] += 1
                    desc = f"{user_name} | {tanggal} {jam} [{tipe}]"
                    service_stats["last_approved_info"] = desc
                    log_message(f"✅ BERHASIL DISETUJUI: {desc}")
                else:
                    log_message(f"❌ Gagal menyetujui ID {item_id}")
                
                # Jeda 1 detik antar approval jika ada antrean lebih dari 1
                time.sleep(1.0)


watcher = AsliiWatcher()


def background_watcher_thread():
    log_message("Watcher Daemon dimulai. Siaga memantau kehadiran...")
    service_stats["status"] = "Active & Watching"
    
    while True:
        try:
            watcher.run_cycle()
        except Exception as e:
            log_message(f"Exception di loop watcher: {e}")
        
        # Jeda interval pemantauan
        time.sleep(POLL_INTERVAL)


# FastAPI Web Server
app = FastAPI(title="Aslii Auto-Approval Watcher")


@app.on_event("startup")
def startup_event():
    # Jalankan daemon watcher di thread terpisah
    t = threading.Thread(target=background_watcher_thread, daemon=True)
    t.start()


@app.get("/", response_class=HTMLResponse)
def index():
    uptime = service_stats["start_time"]
    last_check = service_stats["last_check"] or "Belum ada"
    total = service_stats["total_approved"]
    last_approved = service_stats["last_approved_info"] or "Belum ada"
    status = service_stats["status"]
    
    logs_html = "".join([f"<li style='margin-bottom:4px; font-family:monospace;'>{log}</li>" for log in service_stats["logs"][:25]])
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Aslii HR Auto-Approval Watcher</title>
        <meta http-equiv="refresh" content="10">
        <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0b0f19; color: #f1f5f9; padding: 24px; }}
            .card {{ background: #1e293b; border-radius: 12px; padding: 20px; margin-bottom: 20px; border: 1px solid #334155; }}
            .badge {{ display: inline-block; padding: 4px 12px; border-radius: 9999px; font-size: 13px; font-weight: bold; background: #10b981; color: white; }}
            h1 {{ margin-top: 0; color: #f59e0b; font-size: 24px; }}
            .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 20px; }}
            .stat-box {{ background: #0f172a; padding: 16px; border-radius: 8px; border: 1px solid #1e293b; }}
            .stat-title {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; font-weight: 700; }}
            .stat-val {{ font-size: 20px; font-weight: bold; margin-top: 4px; color: #38bdf8; }}
            ul {{ list-style: none; padding-left: 0; max-height: 400px; overflow-y: auto; background: #0f172a; padding: 12px; border-radius: 8px; font-size: 13px; }}
        </style>
    </head>
    <body>
        <div class="card">
            <h1>⚡ Aslii HR Auto-Approval Watcher</h1>
            <p>Status Service: <span class="badge">{status}</span> &nbsp; (Auto-refresh tiap 10 detik)</p>
            <div class="grid">
                <div class="stat-box">
                    <div class="stat-title">Interval Monitoring</div>
                    <div class="stat-val">{POLL_INTERVAL} Detik</div>
                </div>
                <div class="stat-box">
                    <div class="stat-title">Total Disetujui</div>
                    <div class="stat-val">{total}</div>
                </div>
                <div class="stat-box">
                    <div class="stat-title">Pemeriksaan Terakhir</div>
                    <div class="stat-val" style="font-size: 15px;">{last_check}</div>
                </div>
                <div class="stat-box">
                    <div class="stat-title">Persetujuan Terakhir</div>
                    <div class="stat-val" style="font-size: 14px; color: #a7f3d0;">{last_approved}</div>
                </div>
            </div>
        </div>

        <div class="card">
            <h3>📜 Log Aktivitas Real-time (Terbaru)</h3>
            <ul>
                {logs_html if logs_html else "<li>Belum ada aktivitas.</li>"}
            </ul>
        </div>
    </body>
    </html>
    """
    return html


@app.get("/health")
def health():
    return JSONResponse({
        "status": "healthy",
        "service": "Aslii Auto-Approval Watcher",
        "last_check": service_stats["last_check"],
        "total_approved": service_stats["total_approved"]
    })


@app.get("/trigger")
def manual_trigger():
    threading.Thread(target=watcher.run_cycle).start()
    return {"message": "Cycle triggered manually"}
