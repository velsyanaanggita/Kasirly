# Kasirly — WarungPintar

Smart Point of Sale and Inventory Management System for Small Business.

## Deskripsi Project

Kasirly merupakan aplikasi manajemen toko berbasis web yang membantu pemilik usaha kecil mengelola produk, persediaan, transaksi penjualan, dan laporan secara digital.

Project ini dikembangkan sebagai tugas akhir mata kuliah Dasar-Dasar Pemrograman (DDP).

## Fitur Utama

- Dashboard bisnis
- Autentikasi Google
- Manajemen produk
- Upload foto produk
- Transaksi kasir
- Pengelolaan stok masuk dan keluar
- Riwayat transaksi
- Grafik penjualan dan persediaan
- Laporan penjualan
- Dark mode dan light mode
- Penyimpanan data terpisah untuk setiap pengguna

## Teknologi

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Chart.js
- Google OAuth 2.0

## Cara Instalasi

1. Clone repository.

   `git clone https://github.com/velsyanaanggita/Kasirly.git`

2. Masuk ke folder project.

   `cd Kasirly`

3. Buat virtual environment.

   `python -m venv .venv`

4. Aktifkan virtual environment pada Windows PowerShell.

   `.\.venv\Scripts\Activate.ps1`

5. Instal dependencies.

   `python -m pip install -r requirements.txt`

6. Salin `.env.example` menjadi `.env`, kemudian isi konfigurasi Google OAuth dan secret key yang diperlukan.

7. Jalankan program.

   `python app.py`

8. Buka browser melalui alamat:

   http://127.0.0.1:5000

## Penerapan Konsep Pemrograman

Project ini menerapkan variabel, percabangan, perulangan, function, list, dictionary, exception handling, file handling, modular programming, serta Object-Oriented Programming melalui class Inventory.

## Keamanan

Aplikasi menggunakan autentikasi Google, perlindungan CSRF, validasi input, dan penyimpanan data terpisah untuk setiap pengguna.

File konfigurasi rahasia dan database pengguna tidak disertakan dalam repository.

## Tim Pengembang

Tugas Akhir Dasar-Dasar Pemrograman. 
Kelompok 5 DDP1 D

Fadhil Mahardika Agus 2606887683
Velsyana Tri Anggita 2606806944
Krasivaya Devushka Pardede 2606887935
