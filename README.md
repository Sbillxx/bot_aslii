# Bot Otomasi Persetujuan Absensi Aslii HR

Bot otomatis berbasis Python & Playwright untuk menyetujui (approve) log absensi/kehadiran karyawan dengan status **Pending** pada dashboard HR Aslii lintas bulan.

🌐 **Website**: [https://aslii-dashboard.vercel.app/](https://aslii-dashboard.vercel.app/)

---

## 🚀 Fitur Utama

- **Otomasi Login**: Masuk menggunakan kredensial admin secara otomatis.
- **Navigasi Multi-Bulan**: Mendukung pemilihan bulan otomatis (September, Oktober, November, dst.) melalui pemilih tanggal dashboard.
- **Jeda Antar Approval 1 Detik**: Memberikan jeda waktu 1 detik per approval (dapat disesuaikan) agar tetap stabil dan cepat.
- **Log Real-time Informatif**: Menampilkan nomor urut, sisa antrian, nama karyawan, divisi, tanggal, jam masuk, jenis absen (WFO/WFH), dan status keterlambatan secara jelas.
- **Dua Mode Eksekusi**:
  - `Headless`: Berjalan di latar belakang (background) tanpa membuka jendela browser visual (default).
  - `Headed`: Membuka jendela browser visual (`--headed`) agar Anda dapat memantau bot bekerja secara langsung.
- **Screenshot Bukti**: Menyimpan bukti screenshot per bulan yang diproses (`bukti_approval_Sep.png`, `bukti_approval_Okt.png`, dst.).

---

## 🛠️ Instalasi & Persiapan

1. Pastikan Python 3.10+ sudah terinstal.
2. Install dependensi:
   ```bash
   pip install -r requirements.txt
   ```
3. Install browser Chromium Playwright (jika belum):
   ```bash
   playwright install chromium
   ```

---

## 📖 Cara Penggunaan

### 1. Menyetujui Seluruh Data Pending dari Bulan September sampai November (Default: Jeda 1 Detik)
```bash
python bot_approval.py
```

### 2. Memproses Bulan Tertentu Saja (Misal: Hanya Oktober)
```bash
python bot_approval.py --months Okt
```

### 3. Memproses Beberapa Bulan Tertentu (Misal: September dan Oktober)
```bash
python bot_approval.py --months Sep,Okt
```

### 4. Menjalankan dengan Tampilan Browser Visual (Headed)
```bash
python bot_approval.py --headed
```

### 5. Mengatur Jeda Waktu Kustom (Misal: 2 Detik)
```bash
python bot_approval.py --delay 2.0
```

### 6. Membatasi Jumlah yang Disetujui (Misal: Maksimal 20 Data per Bulan)
```bash
python bot_approval.py --limit 20
```

---

## ⚙️ Konfigurasi Default

Konfigurasi bawaan dalam file `bot_approval.py`:
- **URL**: `https://aslii-dashboard.vercel.app/`
- **Email**: `admin@idrisiyyah.com`
- **Password**: `12345678`
- **Jeda Waktu**: `1.0` detik
- **Bulan Target**: `Sep, Okt, Nov`
