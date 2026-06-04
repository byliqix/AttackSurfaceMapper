import random
import time
import sys

def ketik_teks(teks, jeda=0.03):
    """Fungsi untuk membuat efek mengetik pada terminal."""
    for karakter in teks:
        sys.stdout.write(karakter)
        sys.stdout.flush()
        time.sleep(jeda)
    print()

def main():
    # Menampilkan antarmuka awal
    print("="*50)
    ketik_teks("[*] MENGINISIASI KONEKSI KE SERVER TARGET...")
    time.sleep(0.5)
    ketik_teks("[*] TARGET DITEMUKAN. FIREWALL AKTIF.")
    ketik_teks("[!] PERINGATAN: OTENTIKASI PIN ADMIN DIPERLUKAN (Rentang 1 - 100).")
    print("="*50)
    
    # Inisialisasi variabel game
    pin_rahasia = random.randint(1, 100)
    maks_percobaan = 7
    
    ketik_teks(f"\n[-] MODUL BRUTE FORCE MANUAL DIJALANKAN.")
    ketik_teks(f"[-] MAKSIMAL PERCOBAAN: {maks_percobaan}\n")
    
    # Loop utama permainan
    for percobaan in range(1, maks_percobaan + 1):
        try:
            # Menggunakan prompt kustom
            tebakan = int(input(f"root@kingzhat:~# Masukkan tebakan PIN ({percobaan}/{maks_percobaan}): "))
        except ValueError:
            print("[X] INPUT TIDAK VALID. HARAP MASUKKAN ANGKA (1-100).")
            continue
            
        # Logika pengecekan
        if tebakan == pin_rahasia:
            print("\n[+] AKSES DITERIMA. BYPASS FIREWALL BERHASIL!")
            ketik_teks("[*] MENGUNDUH DATA RAHASIA... SELESAI.")
            break
        elif tebakan < pin_rahasia:
            print("[-] AKSES DITOLAK: Evaluasi sistem menunjukkan PIN terlalu rendah.")
        else:
            print("[-] AKSES DITOLAK: Evaluasi sistem menunjukkan PIN terlalu tinggi.")
            
        # Jika kesempatan habis
        if percobaan == maks_percobaan:
            print("\n[X] KEGAGALAN SISTEM. ALARM TERPICU.")
            ketik_teks("[!] KONEKSI DIPUTUS OLEH SERVER HOST.")
            print(f"[*] PIN yang benar adalah: {pin_rahasia}")

if __name__ == "__main__":
    main()