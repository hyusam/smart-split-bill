# Smart Split Bill

Prototype aplikasi web untuk membaca struk belanja dengan AI dan melakukan split tagihan ke beberapa orang.

---

## Cara Menjalankan

### 1. Clone repo & masuk folder
```bash
git clone <repo-url>
cd smart-split-bill
```

### 2. Buat virtual environment & install dependencies
```bash
python -m venv venv
venv\Scripts\activate       # Windows
pip install -r requirements.txt
```

### 3. Buat file `.env` dan isi Groq API key
```
GROQ_API_KEY=your_groq_api_key_here
```
Dapatkan API key gratis di: https://console.groq.com

### 4. Jalankan aplikasi
```bash
cd app
streamlit run main.py
```

---

## Riset Model AI

### Model yang Diuji

| Model | Tipe | Sumber |
|---|---|---|
| `naver-clova-ix/donut-base-finetuned-cord-v2` | Lokal (HuggingFace) | OCR-free Document Understanding Transformer |
| `meta-llama/llama-4-scout-17b-16e-instruct` | API (Groq) | Vision-Language Model |

---

### Contoh Hasil Pembacaan — Nota 1 (BreadTalk)

**Donut:**
```json
{
  "menu": [
    {"nm": "RUKO SUMMARECON BEKASI", "unitprice": "(021)", "cnt": "1", "price": "BreadTalk"},
    {"nm": "Cream Bruille", "cnt": "1", "price": "14,000"},
    {"nm": "Choco Croissant", "cnt": "1", "price": "10,500"},
    {"nm": "Bank Of Chocolat", "cnt": "1", "price": "7,500"}
  ],
  "sub_total": {"subtotal_price": "43,500", "tax_price": "43,500"},
  "total_price": "43,500"
}
```

**Llama 4 Scout:**
```json
{
  "items": [
    {"name": "Bread Butter Pudding", "qty": 1, "unit_price": 11500, "total_price": 11500},
    {"name": "Cream Bruille", "qty": 1, "unit_price": 14000, "total_price": 14000},
    {"name": "Choco Croissant", "qty": 1, "unit_price": 10500, "total_price": 10500},
    {"name": "Bank Of Chocolat", "qty": 1, "unit_price": 7500, "total_price": 7500}
  ],
  "subtotal": 43500,
  "additional_charges": [],
  "total": 43500
}
```

---

### Contoh Hasil Pembacaan — Nota 2 (Cafe Bee)

**Donut:**
```json
{
  "menu": {"nm": "Cafe Bee", "price": "Jl. Kemang Selatan I No.20"},
  "sub_total": {"subtotal_price": "021-33335800", "tax_price": "45"},
  "total": [
    {"nm": "Kah nangkuny", "unitprice": "7,500", "cnt": "3 x", "price": "22,500"},
    {"nm": "Cap Jay", "unitprice": "17,000", "cnt": "3 x", "price": "51,000"},
    {"nm": "Cumi Goreng Tepung Gurih", "unitprice": "25,000", "cnt": "3 x", "price": "75,000"}
  ]
}
```

**Llama 4 Scout:**
```json
{
  "items": [
    {"name": "Bakso", "qty": 2, "unit_price": 12000, "total_price": 24000},
    {"name": "Calo Hongkong", "qty": 3, "unit_price": 7500, "total_price": 22500},
    {"name": "Cap Jay", "qty": 3, "unit_price": 17000, "total_price": 51000},
    {"name": "Cumi Goreng Tepung Gurih", "qty": 3, "unit_price": 25000, "total_price": 75000}
  ],
  "subtotal": 172500,
  "additional_charges": [{"name": "Pajak", "amount": 18975}],
  "total": 191475
}
```

---

## Analisis Komparasi Model

| Aspek | Donut (lokal) | Llama 4 Scout (API) |
|---|---|---|
| Inference time nota 1 | 1.55s | 1.04s |
| Inference time nota 2 | 1.15s | 0.92s |
| Akurasi item (nota 1) | 3/4 item benar | 4/4 item benar |
| Akurasi item (nota 2) | 2/4 item benar | 3/4 item benar |
| Format output | Fixed (CORD schema) | Fleksibel (custom JSON) |
| Bahasa Indonesia | Buruk | Baik |
| Struktur JSON | Tidak konsisten | Konsisten |
| Butuh internet | Tidak (setelah download) | Ya |
| Cost | Gratis | API quota (gratis tier) |

### Alasan Memilih Llama 4 Scout

Llama 4 Scout dipilih karena:
1. **Akurasi lebih tinggi** — mampu membaca semua item termasuk yang miss di Donut
2. **Format output fleksibel** — bisa dikustomisasi via prompt sesuai kebutuhan aplikasi
3. **Mendukung Bahasa Indonesia** — nama item Indo terbaca lebih baik
4. **Kecepatan lebih cepat** — meski via API, inference time lebih rendah dari Donut lokal
5. **Struktur JSON konsisten** — tidak perlu post-processing kompleks

Donut memiliki keunggulan tidak membutuhkan internet setelah download pertama, namun akurasi yang rendah pada nota berbahasa Indonesia membuatnya kurang cocok untuk use case ini.

---

## Evaluasi & Analisis

### 1. Evaluasi Model Pembaca Bill (Llama 4 Scout)

**Kelebihan:**
- Akurasi tinggi pada teks campuran Indo-English
- Output JSON terstruktur sesuai kebutuhan
- Inference cepat (~1 detik via Groq)
- Mampu membaca pajak dan biaya tambahan lainnya

**Kelemahan:**
- Bergantung pada koneksi internet dan ketersediaan API
- Nama item bisa salah baca jika foto blur (contoh: "Cah Kangkung" → "Calo Hongkong")
- Tidak bisa dijalankan offline
- Bergantung pada rate limit Groq free tier

**Ide Improvement:**
- Pastikan foto jelas atau tambahkan preprocessing gambar (contrast enhancement, denoising) sebelum dikirim ke API
- Tambahkan validasi hasil: cek apakah sum(items) == subtotal, jika tidak minta re-extract
- Fine-tune model lokal khusus nota Indonesia sebagai fallback offline

---

### 2. Evaluasi Produk Web

**Kelebihan:**
- Flow penggunaan jelas dan linear (5 step)
- Bisa split item ke beberapa orang sekaligus (shared item)
- Biaya tambahan (pajak, dll) dibagi proporsional otomatis
- Validasi selisih total ditampilkan

**Kelemahan:**
- Tidak bisa edit hasil ekstraksi AI secara manual
- Tidak ada fitur simpan/export hasil (PDF/screenshot)
- Jika refresh halaman, semua data hilang (tidak ada persistence)
- Belum ada notifikasi jika ada item yang belum di-assign saat hitung

**Ide Improvement:**
- Tambahkan tabel editable untuk koreksi hasil AI
- Tambahkan fitur export ke PDF atau WhatsApp share
- Gunakan `st.session_state` lebih robust atau database sederhana untuk persistence
- Tambahkan fitur history transaksi

---

## Demo Video
Lihat demo lengkap penggunaan aplikasi di folder "demo".