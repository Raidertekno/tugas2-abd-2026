# NASKAH PRESENTASI TUGAS 2 BIG DATA ANALYTICS
## LinkedIn Job Market Analytics

### 1. PEMBICARA PERTAMA (KAMU)
**Materi: Pembukaan, tujuan, dan gambaran sistem**

"Assalamualaikum warahmatullahi wabarakatuh.

Pada kesempatan kali ini, kelompok kami akan mempresentasikan proyek Big Data Analytics dengan judul LinkedIn Job Market Analytics.

Proyek ini bertujuan untuk menganalisis data lowongan pekerjaan dari LinkedIn guna mengetahui tren perekrutan, keterampilan yang paling dibutuhkan perusahaan, serta karakteristik pasar kerja.

Dalam pengembangannya, kami menggunakan Python, Polars, DuckDB, dan Streamlit. Hasil pengolahan data kemudian disajikan dalam bentuk dashboard interaktif agar informasi lebih mudah dipahami.

Selanjutnya, teman saya akan menjelaskan dataset dan proses pengolahan data yang digunakan dalam proyek ini."

---

### 2. PEMBICARA KEDUA (TEMAN 1)
**Materi: Dataset dan preprocessing**

"Terima kasih.

Pada proyek ini, kami menggunakan LinkedIn Job Postings Dataset dengan periode observasi tanggal 12 Januari 2024 sampai 17 Januari 2024.

Dataset yang digunakan terdiri dari dua bagian utama, yaitu Job Postings yang berisi informasi lowongan pekerjaan dan Job Skills yang berisi informasi keterampilan yang dibutuhkan dalam setiap lowongan.

Berdasarkan hasil pengolahan, dataset memiliki total 1.348.454 lowongan pekerjaan, 90.495 perusahaan, dan mencakup empat negara, yaitu United States, United Kingdom, Canada, dan Australia.

Selanjutnya, kami melakukan preprocessing menggunakan library Polars. Tahapan ini meliputi pemeriksaan tipe data, pembersihan data, normalisasi atribut, validasi tanggal, serta pemeriksaan duplikasi dan hubungan antar-data.

Setelah proses tersebut, data disimpan dalam format Parquet agar lebih efisien untuk penyimpanan dan pembacaan.

Hasil validasi menunjukkan bahwa seluruh 1.348.454 identitas lowongan bersifat unik dan tidak ditemukan duplikasi job link. Selain itu, terdapat 26.780.492 asosiasi keterampilan yang berhasil diproses.

Dengan demikian, data yang telah dibersihkan dapat digunakan untuk tahap analisis selanjutnya.

Selanjutnya, teman saya akan menjelaskan hasil analisis dan visualisasi yang telah diperoleh."

---

### 3. PEMBICARA KETIGA (TEMAN 2)
**Materi: Hasil analisis dan interpretasi**

"Terima kasih.

Setelah proses preprocessing selesai, tahap berikutnya adalah melakukan analisis menggunakan DuckDB. Hasil analisis kemudian divisualisasikan melalui dashboard Streamlit menggunakan Plotly.

Terdapat beberapa hasil utama yang kami peroleh.

Pertama, pada analisis keterampilan, Communication menjadi keterampilan dengan jumlah permintaan tertinggi, yaitu sebanyak 365.931 lowongan. Kemudian diikuti Customer Service sebanyak 276.470 lowongan dan Teamwork sebanyak 226.014 lowongan.

Kedua, berdasarkan distribusi jenis pekerjaan, kategori Onsite mendominasi dengan 1.337.633 lowongan, kemudian Hybrid sebanyak 6.562 lowongan dan Remote sebanyak 4.259 lowongan.

Ketiga, pada analisis perusahaan, Health eCareers menempati posisi pertama dengan 41.598 lowongan pekerjaan, diikuti Jobs for Humanity dan TravelNurseSource.

Selain itu, dashboard juga menampilkan analisis posisi pekerjaan, distribusi tingkat jabatan, dan persebaran lowongan berdasarkan negara.

Dari hasil tersebut, dapat diketahui bahwa dataset yang dianalisis menunjukkan dominasi pekerjaan Onsite serta tingginya permintaan terhadap keterampilan komunikasi dan pelayanan pelanggan.

Namun, analisis ini memiliki keterbatasan karena periode observasi hanya mencakup enam hari dan sumber data terbatas pada dataset LinkedIn yang digunakan.

Sebagai kesimpulan, proyek ini menunjukkan bagaimana teknologi Big Data dapat dimanfaatkan untuk mengolah jutaan data lowongan pekerjaan menjadi informasi yang lebih terstruktur dan mudah dianalisis.

Demikian presentasi dari kelompok kami. Terima kasih."

ini untuk teks nya
