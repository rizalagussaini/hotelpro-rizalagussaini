# HotelPro - rizalagussaini

Sistem manajemen hotel berbasis Odoo 18 (Docker), dibangun di Academy JagoFlutter Batch 5.

## Cara menjalankan Odoo

Prasyarat: Docker Desktop sudah berjalan (status "Engine running").

```powershell
cd C:\Academy_JagoFlutter\hotelpro-rizalagussaini
docker compose up -d
docker compose ps
```

1. Buka http://localhost:8069
2. Buat database `hotel` (bahasa Indonesia, negara Indonesia, tanpa demo data)
3. Pasang modul Invoicing (di Odoo berbahasa Indonesia bernama "Penagihan")

Menghentikan: `docker compose down` (data tetap aman di volume Docker).

## Struktur repo

- `docker-compose.yml` : layanan PostgreSQL 16 dan Odoo 18.0
- `addons/` : modul custom hotel (di-mount ke /mnt/extra-addons)
- `CLAUDE.md` : 7 aturan project untuk Claude Code
- `README.md` : dokumen ini

## Lingkungan

- Sistem operasi: Windows <versi, lihat winver>
- RAM: <contoh 8 GB, lihat Task Manager > Performance > Memory>
- Docker Desktop 4.87.0, Docker Engine 29.7.2

## Kendala instalasi dan solusi

| Kendala | Solusi |
|---|---|
| `docker compose up -d` gagal: tidak bisa terhubung ke `dockerDesktopLinuxEngine` | Docker Desktop belum berjalan. Buka aplikasinya, tunggu "Engine running", ulangi perintah. |
| Unduhan image Odoo sangat lama (sekitar 37 menit) | Tunggu sampai selesai. Image hanya diunduh sekali. |
| `git push` via SSH: `Permission denied (publickey)` | SSH key belum terdaftar di GitHub. Remote diganti ke HTTPS: `git remote set-url origin https://github.com/rizalagussaini/hotelpro-rizalagussaini.git` |