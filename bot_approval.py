"""
Bot Otomasi Persetujuan Absensi Aslii HR Dashboard
Website: https://aslii-dashboard.vercel.app/

Fitur:
- Otomasi login admin handal
- Navigasi & Pemilihan Bulan Otomatis (September, Oktober, November, dst.)
- Persetujuan data kehadiran pending otomatis dengan interval 1.0 detik (dapat diubah)
- Mode Headless atau Headed (visual)
- Laporan dan bukti screenshot otomatis
"""

import sys
import time
import argparse
import re
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

DEFAULT_URL = "https://aslii-dashboard.vercel.app/"
DEFAULT_EMAIL = "admin@idrisiyyah.com"
DEFAULT_PASSWORD = "12345678"
DEFAULT_DELAY = 1.0  # Default interval 1 detik

MONTH_NAMES = {
    "1": "Jan", "01": "Jan", "jan": "Jan", "januari": "Jan",
    "2": "Feb", "02": "Feb", "feb": "Feb", "februari": "Feb",
    "3": "Mar", "03": "Mar", "mar": "Mar", "maret": "Mar",
    "4": "Apr", "04": "Apr", "apr": "Apr", "april": "Apr",
    "5": "Mei", "05": "Mei", "mei": "Mei",
    "6": "Jun", "06": "Jun", "jun": "Jun", "juni": "Jun",
    "7": "Jul", "07": "Jul", "jul": "Jul", "juli": "Jul",
    "8": "Agt", "08": "Agt", "agt": "Agt", "agustus": "Agt",
    "9": "Sep", "09": "Sep", "sep": "Sep", "september": "Sep",
    "10": "Okt", "okt": "Okt", "oktober": "Okt",
    "11": "Nov", "nov": "Nov", "november": "Nov",
    "12": "Des", "des": "Des", "desember": "Des",
}


def extract_row_details(button):
    """
    Mengekstrak informasi karyawan dari baris kehadiran
    """
    try:
        card_text = button.evaluate("el => el.closest('div')?.parentElement?.innerText || ''")
        lines = [line.strip() for line in card_text.splitlines() if line.strip()]
        
        name = "Karyawan"
        divisi = ""
        tanggal = "-"
        jam_masuk = "-"
        tipe = "-"
        status_absen = ""

        if lines:
            if len(lines[0]) <= 2 and len(lines) > 1:
                name = lines[1]
                if len(lines) > 2 and "@" not in lines[2]:
                    divisi = lines[2]
            else:
                name = lines[0]
                if len(lines) > 1 and "@" not in lines[1]:
                    divisi = lines[1]

        for i, line in enumerate(lines):
            if line.upper() == "TANGGAL" and i + 1 < len(lines):
                tanggal = lines[i + 1]
            elif line.upper() == "JAM MASUK" and i + 1 < len(lines):
                jam_masuk = lines[i + 1]
            elif line in ["WFO", "WFH"]:
                tipe = line
            elif line in ["Terlambat", "Tepat Waktu"]:
                status_absen = line
                
        desc = f"{name}"
        if divisi:
            desc += f" ({divisi})"
        desc += f" | {tanggal} {jam_masuk}"
        if tipe:
            desc += f" [{tipe}]"
        if status_absen:
            desc += f" [{status_absen}]"
            
        return desc
    except Exception:
        return "Data Kehadiran Karyawan"


def login(page, email, password):
    """
    Melakukan proses login melalui antarmuka web
    """
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Membuka halaman: {DEFAULT_URL} ...")
    page.goto(DEFAULT_URL, wait_until="domcontentloaded")

    # Cek apakah sudah login (misal sesi tersimpan)
    page.wait_for_timeout(1500)
    if page.locator("text='Operasi HR'").count() > 0 or page.locator("button:has-text('Absensi')").count() > 0:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Sesi sudah aktif (sudah login).")
        return True

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Menunggu form login dimuat...")
    try:
        page.wait_for_selector("#login-email", timeout=25000)
    except PlaywrightTimeoutError:
        # Cek sekali lagi apakah sudah dialihkan ke dashboard
        if page.locator("text='Operasi HR'").count() > 0:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Sesi terdeteksi aktif.")
            return True
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Timeout menunggu form login.")
        return False

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Mengisi kredensial ({email}) ...")
    page.locator("#login-email").fill(email)
    page.locator("#login-password").fill(password)

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Mengirim form login...")
    btn = page.locator("button:has-text('Masuk')").first
    if btn.is_visible():
        btn.click()
    else:
        page.keyboard.press("Enter")

    try:
        page.wait_for_selector("text='Operasi HR'", timeout=25000)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Login Berhasil!")
        return True
    except PlaywrightTimeoutError:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Timeout menunggu dashboard setelah login.")
        return False


def navigate_to_attendance(page):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Membuka menu Absensi...")
    absensi_btn = page.locator("button:has-text('Absensi')").first
    if absensi_btn.count() > 0 and absensi_btn.is_visible():
        absensi_btn.click()
    else:
        page.goto(f"{DEFAULT_URL}?tab=attendance", wait_until="domcontentloaded")
        
    page.wait_for_timeout(3500)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Berhasil membuka halaman Daftar Kehadiran.")


def select_month(page, month_code):
    """
    Memilih bulan pada date picker di header:
    month_code: 'Sep', 'Okt', 'Nov', dll.
    """
    clean_code = MONTH_NAMES.get(str(month_code).lower(), month_code.capitalize())
    
    # Cari tombol picker bulan di header (tombol yang berisi tahun misal 2026)
    month_dropdown = page.locator("button:has-text('202')").first
    if month_dropdown.count() == 0:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ Tombol pemilih bulan tidak ditemukan.")
        return False

    current_text = month_dropdown.inner_text().strip()
    if clean_code.lower() in current_text.lower():
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Bulan aktif saat ini: {current_text}")
        return True

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Membuka pemilih bulan (Saat ini: {current_text}) ...")
    month_dropdown.click()
    page.wait_for_timeout(800)

    # Cari tombol bulan target di popover (misal 'Sep', 'Okt', 'Nov')
    target_btn = page.locator(f"button:text-is('{clean_code}')").first
    if target_btn.count() == 0:
        target_btn = page.locator("button").filter(has_text=re.compile(rf"^{clean_code}$", re.I)).first

    if target_btn.count() == 0:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ Tombol bulan '{clean_code}' tidak ditemukan di popover.")
        return False

    target_btn.click()
    page.wait_for_timeout(4000)
    
    new_text = month_dropdown.inner_text().strip()
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Berhasil berganti ke bulan: {new_text}")
    return True


def approve_pending_in_current_month(page, delay=DEFAULT_DELAY, limit=0):
    """
    Menyetujui semua data pending di bulan yang sedang aktif
    """
    setuju_locator = page.locator("button:text-is('Setuju')")
    total_pending = setuju_locator.count()
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Jumlah kehadiran pending terdeteksi: {total_pending} data.")

    if total_pending == 0:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Tidak ada data pending pada bulan ini.")
        return 0

    target_count = limit if limit > 0 else None
    approved_count = 0
    start_time = time.time()

    target_str = f"{target_count} data" if target_count else "Semua data pending hingga tuntas"
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Memulai persetujuan ({target_str}) dengan jeda {delay} detik...")
    print("-" * 65)

    while True:
        if target_count and approved_count >= target_count:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Target limit ({target_count}) tercapai.")
            break

        btn = page.locator("button:text-is('Setuju')").first
        if btn.count() == 0:
            page.wait_for_timeout(2500)
            btn = page.locator("button:text-is('Setuju')").first
            if btn.count() == 0:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Semua data pending pada bulan ini telah tuntas disetujui (0 tersisa).")
                break

        row_desc = extract_row_details(btn)
        btn.scroll_into_view_if_needed()

        try:
            # Klik tombol dan tunggu respon API agar DOM selesai diperbarui
            with page.expect_response(
                lambda r: "attendance" in r.url and r.request.method == "POST",
                timeout=7000
            ):
                btn.click(timeout=4000)
            
            page.wait_for_timeout(350)
            approved_count += 1
            current_pending = page.locator("button:text-is('Setuju')").count()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] [#{approved_count} | Sisa: ~{current_pending}] ✅ Disetujui: {row_desc}")
        except Exception:
            page.wait_for_timeout(1000)
            continue

        # Jeda waktu (default 1.0 detik)
        time.sleep(delay)

    elapsed = round(time.time() - start_time, 1)
    print("-" * 65)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Selesai memproses bulan ini: {approved_count} disetujui dalam {elapsed} detik.")
    return approved_count


def run_bot(headless=True, delay=DEFAULT_DELAY, limit=0, months=None):
    if not months:
        months = ["Sep", "Okt", "Nov"]

    print("=" * 65)
    print("🤖 BOT OTOMASI PERSETUJUAN ABSENSI ASLII")
    print(f"⏱️  Jeda antar persetujuan : {delay} detik")
    print(f"📅 Target Bulan            : {', '.join(months)}")
    print(f"🎯 Target limit per bulan  : {'Semua data pending' if limit == 0 else f'{limit} data'}")
    print(f"🖥️  Mode Browser           : {'Headless (Background)' if headless else 'Headed (Tampil Grafis)'}")
    print("=" * 65)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()

        try:
            if not login(page, DEFAULT_EMAIL, DEFAULT_PASSWORD):
                print("Proses dihentikan karena login gagal.")
                browser.close()
                return

            navigate_to_attendance(page)

            summary_per_month = {}
            start_total_time = time.time()

            for m in months:
                clean_m = MONTH_NAMES.get(str(m).lower(), m)
                print(f"\n==================== BULAN: {clean_m} 2026 ====================")
                
                if select_month(page, clean_m):
                    approved = approve_pending_in_current_month(page, delay=delay, limit=limit)
                    summary_per_month[clean_m] = approved
                    
                    screenshot_name = f"bukti_approval_{clean_m}.png"
                    page.screenshot(path=screenshot_name)
                    print(f"Screenshot disimpan ke: {screenshot_name}")

            total_approved = sum(summary_per_month.values())
            total_elapsed = round(time.time() - start_total_time, 1)
            print("\n" + "=" * 65)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 🎊 SELURUH PROSES BULAN SELESAI!")
            for m, count in summary_per_month.items():
                print(f"  • Bulan {m} 2026 : {count} data disetujui")
            print(f"Total seluruh kehadiran disetujui : {total_approved} data")
            print(f"Total waktu pengerjaan             : {total_elapsed} detik")
            print("=" * 65)

        except KeyboardInterrupt:
            print("\n[!] Dihentikan secara manual oleh pengguna.")
        except Exception as e:
            print(f"\n[ERROR] Terjadi kesalahan: {e}")
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bot Persetujuan Absensi Aslii HR")
    parser.add_argument("--headed", action="store_true", help="Jalankan browser dengan tampilan grafis (default: headless)")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY, help="Jeda antar persetujuan dalam detik (default: 1.0)")
    parser.add_argument("--limit", type=int, default=0, help="Batasan jumlah approval per bulan (0 = semua pending, default: 0)")
    parser.add_argument("--months", type=str, default="Sep,Okt,Nov", help="Daftar bulan yang diproses, pisahkan dengan koma (default: Sep,Okt,Nov)")

    args = parser.parse_args()
    month_list = [m.strip() for m in args.months.split(",") if m.strip()]
    run_bot(headless=not args.headed, delay=args.delay, limit=args.limit, months=month_list)
