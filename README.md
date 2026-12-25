# Sistem Cerdas Guru PAUD / TK

Portal otomatisasi perangkat ajar PAUD / KB / TK berbasis web (PHP + SQLite + Python OOXML + Microsoft Word COM PDF Export) dengan tampilan minimalis putih-hijau yang ramah pengguna.

## Fitur Utama
- **Login Aman** (`LINDA` / `LINDA123`)
- **Manajemen Lembaga, Tahun Ajaran, Semester & Kelas** — mendukung tambah tahun ajaran baru (otomatis menggeser tahun kalender di seluruh dokumen) dan banyak kelas.
- **Manajemen Data Siswa** — tambah satuan, ubah urutan, atau tempel banyak nama sekaligus; jumlah kolom & baris seluruh tabel Word/PDF otomatis menyesuaikan.
- **15 Modul Perangkat Ajar Otomatis (Semester 1 & Semester 2):**
  - `01-PROTA`, `02-PROSEM`, `03-RPM`, `04-RPPH`, `05-ASESMEN-FORMATIF`, `06-ASESMEN-KEAGAMAAN`, `07-ASESMEN-KHAS-RA`, `08-REKAP-SUMATIF`, `09-KOKURIKULER`, `10-DAFTAR-HADIR`, `11-JURNAL-GURU`, `12-BUKU-PENGHUBUNG`, `13-JADWAL-HARIAN`, `14-JADWAL-MINGGUAN`, `15-PROGRAM-TAHUNAN`.
- **Unduh Fleksibel (Word `.docx` & PDF `.pdf`):** per file, per folder modul (`.zip`), atau paket lengkap 15 folder sekaligus (`.zip`).

## Menjalankan Secara Lokal (XAMPP)
1. Letakkan folder proyek di `C:\xampp\htdocs\sistemcerdasguru`.
2. Jalankan **Apache** melalui XAMPP Control Panel.
3. Buka `http://localhost/sistemcerdasguru/` di browser dan masuk dengan `LINDA` / `LINDA123`.
