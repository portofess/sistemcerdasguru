<?php
require_once __DIR__ . '/includes/bootstrap.php';
// Ensure DB & default seeds exist on first visit
db();
?>
<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Sistem Cerdas Guru PAUD &amp; TK — Portal Perangkat Ajar Otomatis</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/style.css?v=1">
</head>
<body>

  <!-- ==================== LOGIN SCREEN ==================== -->
  <div id="loginView" class="login-screen">
    <div class="login-card">
      <div class="brand-badge">
        <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>
          <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>
        </svg>
      </div>
      <h1>Sistem Cerdas Guru</h1>
      <p class="login-subtitle">Portal Otomatisasi Perangkat Ajar PAUD / KB / TK — Cukup isi data sekali, seluruh 15 folder Word &amp; PDF langsung siap diunduh.</p>

      <div id="loginError" class="alert-error hidden"></div>

      <form id="loginForm" autocomplete="off">
        <div class="form-group">
          <label for="loginUser">Nama Pengguna</label>
          <input id="loginUser" class="input" type="text" placeholder="Masukkan nama pengguna" required autofocus>
        </div>
        <div class="form-group">
          <label for="loginPass">Kata Sandi</label>
          <div class="pw-wrap">
            <input id="loginPass" class="input" type="password" placeholder="Masukkan kata sandi" required style="padding-right: 92px;">
            <button type="button" class="pw-toggle" id="togglePwBtn">Tampilkan</button>
          </div>
        </div>
        <button type="submit" class="btn btn-primary btn-lg btn-block" id="loginSubmitBtn">
          Masuk ke Portal
        </button>
      </form>

      <div class="login-hint">
        <strong>Info Akses:</strong> Nama pengguna <code>LINDA</code> &bull; Kata sandi <code>LINDA123</code>
      </div>
    </div>
  </div>

  <!-- ==================== MAIN PORTAL ==================== -->
  <div id="appView" class="hidden">
    <header class="topbar">
      <div class="topbar-inner">
        <div class="brand-row">
          <div class="brand-icon">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>
              <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>
            </svg>
          </div>
          <div>
            <div class="brand-title">Sistem Cerdas Guru PAUD / TK</div>
            <div class="brand-sub" id="topbarSchoolName">KB Al Muawwanah</div>
          </div>
        </div>
        <div class="topbar-right">
          <span class="user-pill" id="topbarUserName">Halo, Ibu Linda</span>
          <button type="button" class="btn btn-outline btn-sm" id="logoutBtn">Keluar</button>
        </div>
      </div>
    </header>

    <nav class="nav-bar">
      <div class="nav-inner">
        <button type="button" class="nav-tab active" data-tab="beranda">
          <span>1. Beranda</span>
        </button>
        <button type="button" class="nav-tab" data-tab="perangkat">
          <span>2. Perangkat Ajar &amp; Unduh (15 Folder)</span>
        </button>
        <button type="button" class="nav-tab" data-tab="siswa">
          <span>3. Data Siswa</span>
        </button>
        <button type="button" class="nav-tab" data-tab="pengaturan">
          <span>4. Lembaga, Kelas &amp; Tahun</span>
        </button>
      </div>
    </nav>

    <main class="container">

      <!-- Global Active Selector (Always visible on Beranda & Perangkat) -->
      <section id="globalContextBar" class="context-bar">
        <div>
          <label for="ctxYear">Tahun Ajaran Aktif</label>
          <select id="ctxYear" class="select"></select>
        </div>
        <div>
          <label>Semester Aktif</label>
          <div class="sem-switch">
            <button type="button" class="sem-btn active" data-sem="1">Semester 1 (Ganjil)</button>
            <button type="button" class="sem-btn" data-sem="2">Semester 2 (Genap)</button>
          </div>
        </div>
        <div>
          <label for="ctxClass">Kelas / Kelompok Aktif</label>
          <select id="ctxClass" class="select"></select>
        </div>
      </section>

      <!-- ==================== TAB 1: BERANDA ==================== -->
      <section id="tab-beranda" class="tab-panel">
        <div class="hero-banner">
          <div>
            <h2 id="heroGreeting">Selamat Datang di Sistem Cerdas Guru</h2>
            <p>
              Semua perangkat ajar PAUD/KB sudah otomatis menyesuaikan <strong>nama lembaga, nama guru, jenjang usia, tahun ajaran, dan daftar siswa</strong> tanpa perlu mengedit Word satu per satu.
            </p>
          </div>
          <div class="btn-row">
            <button type="button" class="btn btn-primary btn-lg" onclick="switchTab('perangkat')">
              Buka &amp; Unduh Perangkat Ajar &rarr;
            </button>
          </div>
        </div>

        <div class="stats-grid" id="homeStats"></div>

        <div class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">Cara Pakai Sangat Mudah (Hanya 3 Langkah)</h3>
              <p class="card-desc">Dirancang sederhana agar langsung paham untuk semester ini maupun tahun ajaran mendatang.</p>
            </div>
          </div>
          <div class="steps-grid">
            <div class="step-card">
              <div>
                <div class="step-num">1</div>
                <h3>Atur Lembaga, Kelas &amp; Tahun</h3>
                <p>Periksa nama sekolah, kepala sekolah, guru kelas, atau klik <strong>Tambah Tahun Ajaran / Kelas</strong> untuk tahun depan.</p>
              </div>
              <button type="button" class="btn btn-soft btn-block" onclick="switchTab('pengaturan')">Buka Pengaturan Lembaga</button>
            </div>
            <div class="step-card">
              <div>
                <div class="step-num">2</div>
                <h3>Periksa Daftar Nama Siswa</h3>
                <p>Tambah atau ubah daftar nama anak di kelas. Seluruh tabel ceklis, daftar hadir, formatif, dan anekdot otomatis menyesuaikan jumlah anak.</p>
              </div>
              <button type="button" class="btn btn-soft btn-block" onclick="switchTab('siswa')">Kelola Data Siswa</button>
            </div>
            <div class="step-card">
              <div>
                <div class="step-num">3</div>
                <h3>Unduh Word atau PDF</h3>
                <p>Unduh satuan per file, per folder modul (01–15), atau langsung unduh <strong>semua 15 folder sekaligus</strong> dalam format Word maupun PDF.</p>
              </div>
              <button type="button" class="btn btn-primary btn-block" onclick="switchTab('perangkat')">Mulai Unduh Perangkat</button>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== TAB 2: PERANGKAT AJAR & UNDUH ==================== -->
      <section id="tab-perangkat" class="tab-panel hidden">
        <!-- Folder Overview Mode -->
        <div id="folderListMode">
          <div class="bundle-banner">
            <div>
              <h3 id="bundleHeading">Paket Lengkap Semester 1 (15 Folder Modul)</h3>
              <p id="bundleSub">Seluruh file otomatis terisi untuk kelas &amp; tahun ajaran yang dipilih di atas.</p>
            </div>
            <div class="btn-row">
              <button type="button" class="btn btn-primary" id="downloadAllWordBtn">
                Unduh Semua 15 Folder (Word .zip)
              </button>
              <button type="button" class="btn btn-pdf" id="downloadAllPdfBtn">
                Unduh Semua 15 Folder (PDF .zip)
              </button>
            </div>
          </div>

          <div class="modules-grid" id="modulesGrid"></div>
        </div>

        <!-- Inside Single Folder Mode -->
        <div id="folderDetailMode" class="hidden">
          <div class="card">
            <div class="card-header">
              <div>
                <button type="button" class="btn btn-outline btn-sm" id="backToFoldersBtn" style="margin-bottom: 12px;">
                  &larr; Kembali ke Semua 15 Folder
                </button>
                <h3 class="card-title" id="detailFolderTitle">03-RPM</h3>
                <p class="card-desc" id="detailFolderDesc"></p>
              </div>
              <div class="btn-row">
                <button type="button" class="btn btn-word" id="detailFolderWordZipBtn">Unduh 1 Folder (Word .zip)</button>
                <button type="button" class="btn btn-pdf" id="detailFolderPdfZipBtn">Unduh 1 Folder (PDF .zip)</button>
              </div>
            </div>

            <div class="form-group" style="max-width: 420px;">
              <input id="fileSearchInput" class="input" type="search" placeholder="Cari pekan atau judul tema (misal: P12, Ramadhan)...">
            </div>

            <div class="file-list" id="detailFilesList"></div>
          </div>
        </div>
      </section>

      <!-- ==================== TAB 3: DATA SISWA ==================== -->
      <section id="tab-siswa" class="tab-panel hidden">
        <div class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">Daftar Siswa Kelas</h3>
              <p class="card-desc">Pilih kelas, lalu ubah, tambah, atau tempel daftar nama siswa. Semua file Word &amp; PDF akan langsung mengikuti daftar ini.</p>
            </div>
            <span class="user-pill" id="studentCountPill">0 Siswa</span>
          </div>

          <div class="form-group" style="max-width: 420px;">
            <label for="studentClassSelect">Pilih Kelas yang Ingin Diatur</label>
            <select id="studentClassSelect" class="select"></select>
          </div>

          <div class="info-callout">
            <strong>Otomatisasi Pintar:</strong> Jumlah kolom di <em>Asesmen Keagamaan, Asesmen Formatif, Asesmen Khas, Rekap Sumatif,</em> baris <em>Daftar Hadir</em>, urutan <em>Ceklis/Hasil Karya/Rubrik</em>, serta pembagian acak-merata <em>Formatif &amp; Catatan Anekdot</em> di <em>RPM</em> akan otomatis menyesuaikan urutan dan total siswa di bawah ini.
          </div>

          <div style="display:flex; gap:10px; flex-wrap:wrap; margin-bottom:16px;">
            <input id="newStudentInput" class="input" type="text" placeholder="Ketik nama siswa baru (contoh: Rafi)" style="max-width: 320px;">
            <button type="button" class="btn btn-soft" id="addSingleStudentBtn">+ Tambah Siswa</button>
            <button type="button" class="btn btn-outline" id="openBulkModalBtn">Tempel Banyak Nama Sekaligus</button>
          </div>

          <div id="studentEditorList" class="student-list"></div>

          <div style="margin-top: 20px; display:flex; gap:12px; flex-wrap:wrap;">
            <button type="button" class="btn btn-primary btn-lg" id="saveStudentsBtn">Simpan Daftar Siswa</button>
          </div>
        </div>
      </section>

      <!-- ==================== TAB 4: LEMBAGA, KELAS & TAHUN ==================== -->
      <section id="tab-pengaturan" class="tab-panel hidden">
        <!-- A. Profil Lembaga -->
        <div class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">A. Profil Lembaga &amp; Pengesahan</h3>
              <p class="card-desc">Data ini otomatis masuk ke kop, identitas, lembar pengesahan, dan referensi seluruh 15 modul.</p>
            </div>
          </div>
          <form id="schoolForm">
            <div class="form-grid-2">
              <div class="form-group">
                <label for="schName">Nama Lembaga / Sekolah</label>
                <input id="schName" class="input" type="text" required>
              </div>
              <div class="form-group">
                <label for="schPrincipal">Nama Kepala Sekolah</label>
                <input id="schPrincipal" class="input" type="text" required>
              </div>
              <div class="form-group">
                <label for="schCity">Kota / Kecamatan (untuk Tanggal TTD)</label>
                <input id="schCity" class="input" type="text" required>
              </div>
              <div class="form-group">
                <label for="schCurriculum">Kurikulum &amp; Referensi</label>
                <select id="schCurriculum" class="select">
                  <option value="aisyiyah">PAUD Aisyiyah (Buku Panduan Kurikulum PAUD Aisyiyah 2024)</option>
                  <option value="ra">RA Kemenag (KMA 1503/2025 &amp; SK Dirjen Pendis 6077/2025)</option>
                </select>
              </div>
              <div class="form-group">
                <label for="schTagline">Subjudul / Naungan Lembaga</label>
                <input id="schTagline" class="input" type="text" placeholder="Misal: PAUD Aisyiyah">
              </div>
            </div>
            <button type="submit" class="btn btn-primary">Simpan Profil Lembaga</button>
          </form>
        </div>

        <!-- B. Tahun Ajaran & Semester -->
        <div class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">B. Tahun Ajaran &amp; Semester</h3>
              <p class="card-desc">Tambahkan tahun ajaran baru (misal 2027/2028) — seluruh tanggal dan tahun di 15 folder otomatis bergeser!</p>
            </div>
          </div>
          <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:end; margin-bottom:16px;">
            <div style="min-width: 210px;">
              <label for="newYearStart" style="display:block; font-weight:700; font-size:14px; margin-bottom:6px;">Tahun Mulai (4 digit)</label>
              <input id="newYearStart" class="input" type="number" min="2024" max="2045" value="2027" placeholder="2027">
            </div>
            <button type="button" class="btn btn-primary" id="addYearBtn">+ Tambah Tahun Ajaran Baru</button>
          </div>
          <div id="yearsList" class="item-list"></div>
        </div>

        <!-- C. Daftar Kelas & Guru -->
        <div class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">C. Daftar Kelas &amp; Guru Kelas</h3>
              <p class="card-desc">Setiap kelas memiliki nama guru, jenjang usia, dan daftar siswanya masing-masing.</p>
            </div>
            <button type="button" class="btn btn-primary" id="openNewClassBtn">+ Tambah Kelas Baru</button>
          </div>
          <div id="classesList" class="item-list"></div>
        </div>

        <!-- D. Sesuaikan Tema & Pekan (Opsional) -->
        <div class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">D. Pengaturan Tema, Tanggal &amp; Fokus Pekan (Opsional)</h3>
              <p class="card-desc">Semua 34 pekan (P01–P18 Sem 1 &amp; P19–P34 Sem 2) sudah terisi otomatis. Anda bisa mengubah Tema, Sub-Tema, Tanggal Pekan, Adab, Doa, atau Hadits fokus bila diperlukan.</p>
            </div>
            <button type="button" class="btn btn-soft" id="toggleWeeksBtn">Tampilkan Daftar 34 Pekan</button>
          </div>
          <div id="weeksEditorWrap" class="hidden">
            <div class="week-table-wrap">
              <table class="week-table">
                <thead>
                  <tr>
                    <th style="width:76px;">Pekan</th>
                    <th>Tema &amp; Sub-Tema</th>
                    <th>Minggu Ke / Tanggal</th>
                    <th>Adab / Doa / Hadits Fokus</th>
                    <th style="width:95px;">Aksi</th>
                  </tr>
                </thead>
                <tbody id="weeksTableBody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

    </main>
  </div>

  <!-- ==================== MODALS ==================== -->
  <!-- Bulk Paste Students Modal -->
  <div id="bulkModal" class="modal-backdrop hidden">
    <div class="modal-card">
      <h3 class="modal-title">Tempel Daftar Nama Siswa</h3>
      <p class="card-desc" style="margin-bottom:14px;">Ketik atau tempel nama-nama siswa dipisahkan dengan <strong>koma (,)</strong> atau <strong>baris baru (Enter)</strong>.</p>
      <div class="form-group">
        <textarea id="bulkStudentsText" class="textarea" placeholder="Contoh:&#10;Alam, Gaffi, Satria, Arash, Khai, Nadzim, Arsyila"></textarea>
      </div>
      <div class="btn-row" style="justify-content:flex-end;">
        <button type="button" class="btn btn-outline" onclick="closeModal('bulkModal')">Batal</button>
        <button type="button" class="btn btn-primary" id="applyBulkStudentsBtn">Masukkan ke Daftar</button>
      </div>
    </div>
  </div>

  <!-- Add/Edit Class Modal -->
  <div id="classModal" class="modal-backdrop hidden">
    <div class="modal-card">
      <h3 class="modal-title" id="classModalTitle">Tambah Kelas Baru</h3>
      <form id="classForm">
        <input type="hidden" id="clsId">
        <div class="form-group">
          <label for="clsName">Nama Kelas (tampilan di portal)</label>
          <input id="clsName" class="input" type="text" placeholder="Contoh: KB 2-3 Tahun (Bu Siti)" required>
        </div>
        <div class="form-group">
          <label for="clsTeacher">Nama Guru Kelas (masuk ke Identitas &amp; TTD)</label>
          <input id="clsTeacher" class="input" type="text" placeholder="Contoh: Siti Nurojiyah, S.H." required>
        </div>
        <div class="form-group">
          <label for="clsAgeGroup">Jenjang Usia</label>
          <select id="clsAgeGroup" class="select">
            <option value="Kelompok Bermain / KB (2-3 tahun)">Kelompok Bermain / KB (2-3 tahun)</option>
            <option value="Kelompok Bermain / KB (3-4 tahun)">Kelompok Bermain / KB (3-4 tahun)</option>
            <option value="Taman Kanak-Kanak / TK A (4-5 tahun)">Taman Kanak-Kanak / TK A (4-5 tahun)</option>
            <option value="Taman Kanak-Kanak / TK B (5-6 tahun)">Taman Kanak-Kanak / TK B (5-6 tahun)</option>
          </select>
        </div>
        <div class="form-grid-2">
          <div class="form-group">
            <label for="clsChildAge">Label Usia Anak di RPM</label>
            <input id="clsChildAge" class="input" type="text" value="3 tahun" placeholder="Contoh: 3 tahun">
          </div>
          <div class="form-group">
            <label for="clsAlokasi">Alokasi Waktu</label>
            <select id="clsAlokasi" class="select">
              <option value="5 hari efektif">5 hari efektif</option>
              <option value="5-6 hari efektif">5-6 hari efektif</option>
              <option value="6 hari efektif">6 hari efektif</option>
            </select>
          </div>
        </div>
        <div class="form-group" id="clsInitialStudentsWrap">
          <label for="clsInitialStudents">Daftar Nama Siswa Awal (opsional, pisahkan koma)</label>
          <textarea id="clsInitialStudents" class="textarea" style="min-height:80px;" placeholder="Contoh: Alam, Gaffi, Satria, Arash..."></textarea>
        </div>
        <div class="btn-row" style="justify-content:flex-end;">
          <button type="button" class="btn btn-outline" onclick="closeModal('classModal')">Batal</button>
          <button type="submit" class="btn btn-primary">Simpan Kelas</button>
        </div>
      </form>
    </div>
  </div>

  <!-- Edit Week Override Modal -->
  <div id="weekModal" class="modal-backdrop hidden">
    <div class="modal-card">
      <h3 class="modal-title" id="weekModalTitle">Ubah Data Pekan</h3>
      <form id="weekForm">
        <input type="hidden" id="wkNum">
        <div class="form-group">
          <label for="wkTema">Tema</label>
          <input id="wkTema" class="input" type="text" required>
        </div>
        <div class="form-group">
          <label for="wkSubTema">Sub Tema</label>
          <input id="wkSubTema" class="input" type="text" required>
        </div>
        <div class="form-group">
          <label for="wkMinggu">Minggu Ke / Tanggal</label>
          <input id="wkMinggu" class="input" type="text" required>
        </div>
        <div class="form-group">
          <label for="wkAdab">Adab Fokus Pekan Ini</label>
          <input id="wkAdab" class="input" type="text">
        </div>
        <div class="form-group">
          <label for="wkDoa">Doa Fokus Pekan Ini</label>
          <input id="wkDoa" class="input" type="text">
        </div>
        <div class="form-group">
          <label for="wkHadits">Hadits Fokus Pekan Ini</label>
          <input id="wkHadits" class="input" type="text">
        </div>
        <div class="btn-row" style="justify-content:flex-end;">
          <button type="button" class="btn btn-outline" onclick="closeModal('weekModal')">Batal</button>
          <button type="submit" class="btn btn-primary">Simpan Perubahan Pekan</button>
        </div>
      </form>
    </div>
  </div>

  <!-- Loading Overlay -->
  <div id="loadingOverlay" class="loading-overlay hidden">
    <div class="loading-box">
      <div class="spinner"></div>
      <h3 style="margin:0 0 8px; font-size:18px;" id="loadingTitle">Sedang Menyiapkan Berkas...</h3>
      <p style="margin:0; color:var(--text-muted); font-size:14.5px;" id="loadingDesc">Mohon tunggu sebentar, sistem sedang menyusun berkas otomatis sesuai data kelas Anda.</p>
    </div>
  </div>

  <!-- Toast Notification -->
  <div id="toast" class="toast hidden"></div>

  <script src="assets/app.js?v=1"></script>
</body>
</html>
