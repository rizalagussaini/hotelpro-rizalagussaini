# PRD HotelPro — Bagian Reservasi

## 1. Latar Belakang
Resepsionis Jago Hotel mencatat pemesanan per tipe kamar dan perlu melihat total harga per malam. Tarif berbeda tiap malam (akhir pekan, musim), sehingga total saja tidak cukup. Varian LIK-01: **C — diskon menginap panjang**.

## 2. Pengguna & Peran
- **Resepsionis**: membuat reservasi, konfirmasi, check-in, check-out, batal, no-show.
- **Manajer**: mengatur tipe kamar, rate plan, musim, dan override.
- **Sistem lain (Pertemuan 6)**: app Flutter memanggil aksi lewat REST API.

## 3. Alur Bisnis
1. Resepsionis memilih tamu, tipe kamar, tanggal check-in/out, jumlah dewasa dan anak.
2. Rate plan default terisi otomatis.
3. Sistem membuat satu baris malam per tanggal beserta tarifnya.
4. Sistem menghitung extra tamu, diskon menginap panjang, dan total.
5. Reservasi dikonfirmasi (Pending → Confirmed).
6. Saat tamu datang, resepsionis menetapkan kamar fisik lalu check-in.
7. Saat tamu pulang, check-out dan kamar menjadi Kotor.

## 4. Data yang Dikelola
- **hotel.room.type**: nama, kode, kapasitas dasar, kapasitas maks, tarif dasar, extra dewasa, extra anak.
- **hotel.room**: nomor, lantai, tipe kamar, status kamar, status housekeeping.
- **hotel.rate.plan**: nama, tipe kamar, paket makan, tarif dasar, default.
- **hotel.rate.season**: rate plan, nama, tanggal mulai/akhir, hari berlaku, persen, prioritas.
- **hotel.rate.override**: rate plan, tanggal, tarif (Monetary). Satu tanggal hanya boleh punya satu override per rate plan.
- **hotel.reservation**: nomor (sequence), tamu (res.partner), tipe kamar, rate plan, kamar fisik (opsional), check-in, check-out, dewasa, anak, status, jumlah malam, subtotal kamar, diskon, extra tamu, total.
- **hotel.reservation.night**: reservasi, tanggal, tarif, extra tamu, total, sudah ditagih. Tanggal unik per reservasi.

Semua uang memakai Monetary + `currency_id`.

## 5. Aturan Bisnis
1. Malam = tanggal check-in sampai sehari sebelum check-out. Jumlah malam = check-out − check-in.
2. Check-out harus setelah check-in (minimal 1 malam).
3. Dewasa ≥ 1 dan total tamu (dewasa + anak) ≤ kapasitas maks tipe kamar.
4. Kamar fisik dan rate plan harus milik tipe kamar reservasi.
5. Tarif satu malam: override rate plan untuk tanggal itu > musim prioritas tertinggi yang cocok tanggal dan hari > tarif dasar rate plan.
6. Tarif malam yang sudah ada tidak dihitung ulang, kecuali tipe kamar atau rate plan diganti (selama belum ada malam yang ditagih).
7. Dewasa di atas kapasitas dasar kena extra dewasa per orang per malam.
8. Status hanya berubah lewat aksi (Konfirmasi, Check-in, Check-out, Batal, No-show), dicek di method.
9. Check-in hanya dari Confirmed dan wajib ada kamar fisik.
10. Malam yang sudah ditagihkan tidak boleh dihapus.
11. **(Varian C)** Jika jumlah malam ≥ 7, diskon 10% dari subtotal tarif kamar (jumlah tarif semua malam).
12. **(Varian C)** Diskon tidak berlaku untuk extra tamu.
13. **(Varian C)** Diskon dibulatkan ke rupiah terdekat. Baris malam tidak diubah, diskon disimpan terpisah.
14. Field status tidak bisa ditulis langsung, termasuk lewat API.
15. Tipe kamar, rate plan, dan tanggal tidak boleh diubah jika ada malam yang sudah ditagih atau status sudah Check-out.
16. Hanya satu rate plan default per tipe kamar.

## 6. Contoh Angka
Deluxe King, tarif dasar Rp850.000, musim Akhir Pekan (Jum, Sab) +15% = Rp977.500, extra dewasa Rp200.000, kapasitas dasar 2.

| Kasus | Hitungan | Hasil |
|---|---|---|
| 7 malam, Sen 11 – Sen 18 Jan 2027, 2 dewasa | 5 × 850.000 + 2 × 977.500 = 6.205.000. Diskon 10% = 620.500 | Total **Rp5.584.500** |
| 7 malam yang sama, 3 dewasa | Kamar 5.584.500 + extra 7 × 200.000 = 1.400.000 (extra tidak didiskon) | Total **Rp6.984.500** |
| 6 malam, Sen 11 – Min 17 Jan 2027, 2 dewasa | 4 × 850.000 + 2 × 977.500 = 5.355.000 | Total **Rp5.355.000** (tanpa diskon) |
| 5 malam, Kam 14 – Sen 19 Jan 2027, 3 dewasa (studi kasus slide) | 3 × 850.000 + 2 × 977.500 + 5 × 200.000 | Total **Rp5.505.000** (tanpa diskon) |
| Jum 25 Des 2026, musim Natal +40% (prioritas 10) mengalahkan Akhir Pekan +15% (prioritas 0) | 850.000 × 1,40 | **Rp1.190.000** |
| Kam 31 Des 2026, override Rp1.700.000 mengalahkan musim Natal | override | **Rp1.700.000** |

## 7. Di Luar Cakupan
- Pembayaran, invoice, pajak "++", service charge (Pertemuan 4).
- Anti double booking (Pertemuan 3).
- App Flutter.
- Hitungan extra anak: jumlah anak dicatat dan ikut batas kapasitas maks, tetapi biaya extra anak belum dihitung sampai tarif dan aturannya dikonfirmasi.

## 8. Kriteria Selesai
- Jum–Min Deluxe 2 dewasa menghasilkan 2 baris malam @977.500, total Rp1.955.000.
- Check-out = check-in ditolak ("minimal 1 malam").
- 5 dewasa di Deluxe King ditolak (maks 4).
- Check-in dari Pending ditolak dengan pesan berbahasa Indonesia.
- Check-in tanpa kamar fisik ditolak.
- Kamar Superior di reservasi Deluxe ditolak.
- 14–19 Jan menghasilkan tepat 5 baris malam.
- Tarif musim diubah setelah reservasi dibuat: baris malam lama tidak berubah.
- 31 Des memakai override Rp1.700.000, bukan tarif musim.
- Mengubah status lewat write langsung (bukan aksi) ditolak.
- Mengganti rate plan pada reservasi yang punya malam sudah ditagih ditolak.
- **(Varian C)** 7 malam 2 dewasa = Rp5.584.500, diskon Rp620.500.
- **(Varian C)** 6 malam tidak mendapat diskon (Rp5.355.000).
- **(Varian C)** 7 malam 3 dewasa = Rp6.984.500 (diskon tidak menyentuh extra).

## Diagram Status Reservasi
```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Confirmed: Konfirmasi
    Pending --> Dibatalkan: Batal
    Pending --> NoShow: No-show
    Confirmed --> CheckIn: Check-in
    Confirmed --> Dibatalkan: Batal
    Confirmed --> NoShow: No-show
    CheckIn --> CheckOut: Check-out
    CheckOut --> [*]
    Dibatalkan --> [*]
    NoShow --> [*]
```
Panah yang sengaja tidak ada: Pending → Check-in, Pending → Check-out, Check-out → Check-in, Dibatalkan → Check-in, dan Check-in → Dibatalkan.

## Diagram Relasi Data
```mermaid
erDiagram
    ROOM_TYPE ||--o{ ROOM : memiliki
    ROOM_TYPE ||--o{ RATE_PLAN : memiliki
    RATE_PLAN ||--o{ RATE_SEASON : memiliki
    RATE_PLAN ||--o{ RATE_OVERRIDE : memiliki
    ROOM_TYPE ||--o{ RESERVATION : dipesan
    RATE_PLAN ||--o{ RESERVATION : dipakai
    ROOM |o--o{ RESERVATION : ditetapkan
    PARTNER ||--o{ RESERVATION : tamu
    RESERVATION ||--|{ NIGHT : berisi
```