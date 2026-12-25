// Sistem Cerdas Guru PAUD/TK — Frontend Controller
const STATE = {
  user: null,
  school: null,
  years: [],
  classes: [],
  overrides: {},
  catalog: null,
  activeYearId: null,
  activeSemester: '1',
  activeClassId: null,
  activeTab: 'beranda',
  openedModuleCode: null,
  editingStudents: [],
};

function $(id) { return document.getElementById(id); }

function escHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function showToast(msg, isError = false) {
  const el = $('toast');
  el.textContent = msg;
  el.className = 'toast' + (isError ? ' error' : '');
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.add('hidden'), 3600);
}

function showLoading(title, desc) {
  $('loadingTitle').textContent = title || 'Sedang Menyiapkan Berkas...';
  $('loadingDesc').textContent = desc || 'Mohon tunggu sebentar...';
  $('loadingOverlay').classList.remove('hidden');
}

function hideLoading() {
  $('loadingOverlay').classList.add('hidden');
}

function openModal(id) { $(id).classList.remove('hidden'); }
function closeModal(id) { $(id).classList.add('hidden'); }

async function api(action, payload = null) {
  const opts = payload !== null
    ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }
    : { method: 'GET' };
  const res = await fetch(`api.php?action=${encodeURIComponent(action)}`, opts);
  const data = await res.json();
  if (!res.ok || !data.ok) {
    throw new Error(data.error || 'Terjadi kesalahan pada server.');
  }
  return data;
}

// ==================== AUTH ====================
async function initAuth() {
  try {
    const me = await api('me');
    if (me.authenticated) {
      STATE.user = me.user;
      await enterPortal();
    } else {
      $('loginView').classList.remove('hidden');
      $('appView').classList.add('hidden');
    }
  } catch (e) {
    $('loginView').classList.remove('hidden');
  }
}

$('togglePwBtn').addEventListener('click', () => {
  const inp = $('loginPass');
  const isPw = inp.type === 'password';
  inp.type = isPw ? 'text' : 'password';
  $('togglePwBtn').textContent = isPw ? 'Sembunyi' : 'Tampilkan';
});

$('loginForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  $('loginError').classList.add('hidden');
  const btn = $('loginSubmitBtn');
  btn.disabled = true;
  btn.textContent = 'Sedang masuk...';
  try {
    const res = await api('login', {
      username: $('loginUser').value.trim(),
      password: $('loginPass').value,
    });
    STATE.user = res.user;
    await enterPortal();
  } catch (err) {
    $('loginError').textContent = err.message;
    $('loginError').classList.remove('hidden');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Masuk ke Portal';
  }
});

$('logoutBtn').addEventListener('click', async () => {
  await api('logout');
  STATE.user = null;
  $('appView').classList.add('hidden');
  $('loginView').classList.remove('hidden');
  $('loginPass').value = '';
});

async function enterPortal() {
  $('loginView').classList.add('hidden');
  $('appView').classList.remove('hidden');
  $('topbarUserName').textContent = `Halo, ${STATE.user.display_name || 'Ibu Linda'}`;
  await refreshState();
}

async function refreshState() {
  const data = await api('state');
  STATE.school = data.school;
  STATE.years = data.years;
  STATE.classes = data.classes;
  STATE.overrides = data.overrides || {};
  STATE.catalog = data.catalog;

  if (!STATE.activeYearId || !STATE.years.some(y => y.id == STATE.activeYearId)) {
    const defY = STATE.years.find(y => y.is_default == 1) || STATE.years[0];
    STATE.activeYearId = defY ? defY.id : null;
  }
  if (!STATE.activeClassId || !STATE.classes.some(c => c.id == STATE.activeClassId)) {
    STATE.activeClassId = STATE.classes[0] ? STATE.classes[0].id : null;
  }

  renderAll();
}

function getActiveYear() {
  return STATE.years.find(y => y.id == STATE.activeYearId) || STATE.years[0];
}

function getActiveClass() {
  return STATE.classes.find(c => c.id == STATE.activeClassId) || STATE.classes[0];
}

// ==================== TABS ====================
function switchTab(tab) {
  STATE.activeTab = tab;
  document.querySelectorAll('.nav-tab').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tab);
  });
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.add('hidden'));
  $(`tab-${tab}`).classList.remove('hidden');

  // Show global context bar on Beranda & Perangkat
  $('globalContextBar').classList.toggle('hidden', !(tab === 'beranda' || tab === 'perangkat'));

  if (tab === 'perangkat') {
    STATE.openedModuleCode = null;
    $('folderListMode').classList.remove('hidden');
    $('folderDetailMode').classList.add('hidden');
    renderModulesGrid();
  } else if (tab === 'siswa') {
    loadStudentEditor(STATE.activeClassId);
  }
}

document.querySelectorAll('.nav-tab').forEach(btn => {
  btn.addEventListener('click', () => switchTab(btn.dataset.tab));
});

// ==================== GLOBAL CONTEXT SELECTORS ====================
function renderContextSelectors() {
  $('topbarSchoolName').textContent = `${STATE.school.school_name} • ${STATE.school.city}`;

  const ySel = $('ctxYear');
  ySel.innerHTML = STATE.years.map(y =>
    `<option value="${y.id}" ${y.id == STATE.activeYearId ? 'selected' : ''}>Tahun Ajaran ${escHtml(y.label)}</option>`
  ).join('');

  const cSel = $('ctxClass');
  cSel.innerHTML = STATE.classes.map(c =>
    `<option value="${c.id}" ${c.id == STATE.activeClassId ? 'selected' : ''}>${escHtml(c.class_name)} (${c.students.length} anak)</option>`
  ).join('');

  document.querySelectorAll('.sem-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.sem === STATE.activeSemester);
  });
}

$('ctxYear').addEventListener('change', (e) => {
  STATE.activeYearId = Number(e.target.value);
  renderAll();
});

$('ctxClass').addEventListener('change', (e) => {
  STATE.activeClassId = Number(e.target.value);
  renderAll();
});

document.querySelectorAll('.sem-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    STATE.activeSemester = btn.dataset.sem;
    renderAll();
  });
});

// ==================== RENDER ALL ====================
function renderAll() {
  renderContextSelectors();
  renderBeranda();
  renderModulesGrid();
  if (STATE.openedModuleCode) {
    renderFolderDetail(STATE.openedModuleCode);
  }
  renderSettings();
  loadStudentEditor($('studentClassSelect').value || STATE.activeClassId);
}

// ==================== TAB 1: BERANDA ====================
function renderBeranda() {
  const cls = getActiveClass();
  const yr = getActiveYear();
  const semFiles = STATE.catalog.semesters[STATE.activeSemester] || {};
  const totalFiles = Object.values(semFiles).reduce((a, arr) => a + arr.length, 0);

  $('heroGreeting').textContent = `Selamat Datang, ${STATE.user.display_name || 'Ibu Linda'}`;
  $('homeStats').innerHTML = `
    <div class="stat-card">
      <div class="stat-label">Lembaga &amp; Tahun Ajaran</div>
      <div class="stat-val" style="font-size:21px;">${escHtml(STATE.school.school_name)}</div>
      <div class="stat-sub">TA ${escHtml(yr.label)} &bull; Semester ${STATE.activeSemester}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Kelas &amp; Guru Aktif</div>
      <div class="stat-val" style="font-size:19px;">${escHtml(cls.teacher_name)}</div>
      <div class="stat-sub">${escHtml(cls.age_group)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Jumlah Siswa Aktif</div>
      <div class="stat-val">${cls.students.length} Anak</div>
      <div class="stat-sub">${escHtml(cls.students.slice(0, 4).map(s => s.name).join(', '))}${cls.students.length > 4 ? ', dll.' : ''}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Perangkat Siap Unduh</div>
      <div class="stat-val">15 Folder</div>
      <div class="stat-sub">${totalFiles} file Word &amp; PDF siap otomatis</div>
    </div>
  `;
}

// ==================== TAB 2: PERANGKAT AJAR (15 FOLDERS) ====================
function buildDownloadUrl(action, format, moduleCode = '', file = '') {
  const params = new URLSearchParams({
    action,
    format,
    class_id: STATE.activeClassId,
    year_id: STATE.activeYearId,
    semester: STATE.activeSemester,
  });
  if (moduleCode) params.set('module', moduleCode);
  if (file) params.set('file', file);
  return `download.php?${params.toString()}`;
}

async function triggerDownload(url, title, desc) {
  showLoading(title, desc);
  try {
    const res = await fetch(url);
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(txt || 'Gagal mengunduh berkas.');
    }
    const blob = await res.blob();
    const cd = res.headers.get('Content-Disposition') || '';
    const match = cd.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : 'perangkat-ajar.zip';

    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    showToast(`Berhasil mengunduh: ${filename}`);
  } catch (err) {
    showToast(err.message, true);
  } finally {
    hideLoading();
  }
}

$('downloadAllWordBtn').addEventListener('click', () => {
  triggerDownload(
    buildDownloadUrl('all', 'docx'),
    'Menyiapkan Semua 15 Folder (Word)...',
    'Sistem sedang menyusun seluruh berkas Word Semester ' + STATE.activeSemester + ' sesuai data siswa & kelas Anda.'
  );
});

$('downloadAllPdfBtn').addEventListener('click', () => {
  triggerDownload(
    buildDownloadUrl('all', 'pdf'),
    'Menyiapkan Semua 15 Folder (PDF)...',
    'Konversi seluruh berkas ke PDF via Microsoft Word membutuhkan sekitar 1–2 menit saat pertama kali. Mohon jangan tutup halaman.'
  );
});

function renderModulesGrid() {
  const yr = getActiveYear();
  const cls = getActiveClass();
  const semMap = STATE.catalog.semesters[STATE.activeSemester] || {};
  const totalFiles = Object.values(semMap).reduce((a, arr) => a + arr.length, 0);

  $('bundleHeading').textContent = `Paket Lengkap Semester ${STATE.activeSemester} — ${cls.class_name} (TA ${yr.label})`;
  $('bundleSub').textContent = `Total ${totalFiles} file di dalam 15 folder. Otomatis terisi: Guru ${cls.teacher_name}, ${cls.students.length} siswa, ${STATE.school.school_name}.`;

  const grid = $('modulesGrid');
  grid.innerHTML = STATE.catalog.modules.map(mod => {
    const files = semMap[mod.code] || [];
    return `
      <div class="module-card">
        <div>
          <div class="module-top">
            <span class="module-code">${escHtml(mod.code)}</span>
            <span class="file-count-pill">${files.length} File</span>
          </div>
          <h4>${escHtml(mod.title)}</h4>
          <p>${escHtml(mod.desc)}</p>
        </div>
        <div class="module-actions">
          <button type="button" class="btn btn-soft btn-sm btn-open-folder" onclick="openFolder('${escHtml(mod.code)}')">
            Buka Isi Folder
          </button>
          <button type="button" class="btn btn-word btn-sm" onclick="downloadFolder('${escHtml(mod.code)}', 'docx')">
            Word ZIP
          </button>
          <button type="button" class="btn btn-pdf btn-sm" onclick="downloadFolder('${escHtml(mod.code)}', 'pdf')">
            PDF ZIP
          </button>
        </div>
      </div>
    `;
  }).join('');
}

function downloadFolder(code, fmt) {
  const label = fmt === 'pdf' ? 'PDF' : 'Word';
  triggerDownload(
    buildDownloadUrl('folder', fmt, code),
    `Menyiapkan Folder ${code} (${label})...`,
    fmt === 'pdf'
      ? 'Sedang mengonversi seluruh file folder ini ke PDF yang rapi via Microsoft Word...'
      : 'Sedang menyusun seluruh file Word di folder ini sesuai data kelas Anda...'
  );
}

function openFolder(code) {
  STATE.openedModuleCode = code;
  $('fileSearchInput').value = '';
  $('folderListMode').classList.add('hidden');
  $('folderDetailMode').classList.remove('hidden');
  renderFolderDetail(code);
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

$('backToFoldersBtn').addEventListener('click', () => {
  STATE.openedModuleCode = null;
  $('folderDetailMode').classList.add('hidden');
  $('folderListMode').classList.remove('hidden');
});

$('fileSearchInput').addEventListener('input', () => {
  if (STATE.openedModuleCode) renderFolderDetail(STATE.openedModuleCode);
});

function renderFolderDetail(code) {
  const mod = STATE.catalog.modules.find(m => m.code === code);
  const files = (STATE.catalog.semesters[STATE.activeSemester] || {})[code] || [];
  const q = $('fileSearchInput').value.trim().toLowerCase();

  $('detailFolderTitle').textContent = `${mod.code} — ${mod.title}`;
  $('detailFolderDesc').textContent = `${mod.desc} (${files.length} file untuk Semester ${STATE.activeSemester})`;
  $('detailFolderWordZipBtn').onclick = () => downloadFolder(code, 'docx');
  $('detailFolderPdfZipBtn').onclick = () => downloadFolder(code, 'pdf');

  const filtered = files.filter(f => !q || f.label.toLowerCase().includes(q) || f.template_file.toLowerCase().includes(q));
  const list = $('detailFilesList');
  if (!filtered.length) {
    list.innerHTML = `<div class="info-callout">Tidak ada file yang cocok dengan kata kunci "${escHtml(q)}".</div>`;
    return;
  }

  list.innerHTML = filtered.map((f, i) => {
    const wkMeta = f.week_num ? getEffectiveWeekMeta(f.week_num) : null;
    const badge = f.week_num ? `P${String(f.week_num).padStart(2, '0')}` : String(i + 1);
    const sub = wkMeta ? `${wkMeta.tema} — ${wkMeta.sub_tema}` : `Dokumen siap cetak (${getActiveClass().class_name})`;
    return `
      <div class="file-item">
        <div class="file-info">
          <div class="file-num">${badge}</div>
          <div>
            <div class="file-title">${escHtml(f.label)}</div>
            <div class="file-meta">${escHtml(sub)}</div>
          </div>
        </div>
        <div class="btn-row">
          <button type="button" class="btn btn-word btn-sm" onclick="downloadSingle('${escHtml(code)}', '${escHtml(f.template_file)}', 'docx')">
            Unduh Word
          </button>
          <button type="button" class="btn btn-pdf btn-sm" onclick="downloadSingle('${escHtml(code)}', '${escHtml(f.template_file)}', 'pdf')">
            Unduh PDF
          </button>
        </div>
      </div>
    `;
  }).join('');
}

function downloadSingle(code, tplFile, fmt) {
  triggerDownload(
    buildDownloadUrl('file', fmt, code, tplFile),
    `Menyiapkan File ${fmt.toUpperCase()}...`,
    fmt === 'pdf'
      ? 'Sedang mengonversi dokumen ke PDF rapi via Microsoft Word...'
      : 'Sedang membuat dokumen Word sesuai data kelas Anda...'
  );
}

// ==================== TAB 3: DATA SISWA ====================
function loadStudentEditor(classId) {
  const sel = $('studentClassSelect');
  sel.innerHTML = STATE.classes.map(c =>
    `<option value="${c.id}" ${c.id == classId ? 'selected' : ''}>${escHtml(c.class_name)} — ${escHtml(c.teacher_name)}</option>`
  ).join('');
  const cls = STATE.classes.find(c => c.id == sel.value) || STATE.classes[0];
  STATE.editingStudents = cls ? cls.students.map(s => s.name) : [];
  renderStudentRows();
}

$('studentClassSelect').addEventListener('change', (e) => {
  loadStudentEditor(Number(e.target.value));
});

function renderStudentRows() {
  $('studentCountPill').textContent = `${STATE.editingStudents.length} Siswa`;
  const wrap = $('studentEditorList');
  if (!STATE.editingStudents.length) {
    wrap.innerHTML = `<div class="info-callout">Belum ada siswa di kelas ini. Tambahkan nama siswa di atas.</div>`;
    return;
  }
  wrap.innerHTML = STATE.editingStudents.map((nm, i) => `
    <div class="student-row">
      <div class="student-idx">${i + 1}</div>
      <input class="input" type="text" value="${escHtml(nm)}" onchange="updateStudentName(${i}, this.value)">
      <button type="button" class="mini-btn" title="Naik" onclick="moveStudent(${i}, -1)" ${i === 0 ? 'disabled' : ''}>&uarr;</button>
      <button type="button" class="mini-btn" title="Turun" onclick="moveStudent(${i}, 1)" ${i === STATE.editingStudents.length - 1 ? 'disabled' : ''}>&darr;</button>
      <button type="button" class="mini-btn del" title="Hapus" onclick="removeStudent(${i})">&times;</button>
    </div>
  `).join('');
}

function updateStudentName(idx, val) {
  STATE.editingStudents[idx] = val.trim();
}

function moveStudent(idx, delta) {
  const target = idx + delta;
  if (target < 0 || target >= STATE.editingStudents.length) return;
  const tmp = STATE.editingStudents[idx];
  STATE.editingStudents[idx] = STATE.editingStudents[target];
  STATE.editingStudents[target] = tmp;
  renderStudentRows();
}

function removeStudent(idx) {
  STATE.editingStudents.splice(idx, 1);
  renderStudentRows();
}

$('addSingleStudentBtn').addEventListener('click', () => {
  const inp = $('newStudentInput');
  const v = inp.value.trim();
  if (!v) return;
  STATE.editingStudents.push(v);
  inp.value = '';
  renderStudentRows();
});

$('newStudentInput').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    e.preventDefault();
    $('addSingleStudentBtn').click();
  }
});

$('openBulkModalBtn').addEventListener('click', () => {
  $('bulkStudentsText').value = STATE.editingStudents.join(', ');
  openModal('bulkModal');
});

$('applyBulkStudentsBtn').addEventListener('click', () => {
  const raw = $('bulkStudentsText').value;
  const parsed = raw.split(/[\n,;]+/).map(s => s.trim()).filter(Boolean);
  if (!parsed.length) {
    showToast('Daftar nama masih kosong.', true);
    return;
  }
  STATE.editingStudents = parsed;
  closeModal('bulkModal');
  renderStudentRows();
  showToast(`${parsed.length} nama dimasukkan. Jangan lupa klik "Simpan Daftar Siswa".`);
});

$('saveStudentsBtn').addEventListener('click', async () => {
  const classId = Number($('studentClassSelect').value);
  const clean = STATE.editingStudents.map(s => s.trim()).filter(Boolean);
  if (!clean.length) {
    showToast('Minimal harus ada 1 siswa.', true);
    return;
  }
  try {
    await api('save_students', { class_id: classId, students: clean });
    await refreshState();
    showToast(`Berhasil menyimpan ${clean.length} siswa! Semua perangkat Word & PDF otomatis menyesuaikan.`);
  } catch (err) {
    showToast(err.message, true);
  }
});

// ==================== TAB 4: LEMBAGA, TAHUN, KELAS, PEKAN ====================
function renderSettings() {
  // School Profile
  $('schName').value = STATE.school.school_name || '';
  $('schPrincipal').value = STATE.school.principal_name || '';
  $('schCity').value = STATE.school.city || '';
  $('schCurriculum').value = STATE.school.curriculum_mode || 'aisyiyah';
  $('schTagline').value = STATE.school.school_tagline || '';

  // Suggest next year start
  const maxY = Math.max(...STATE.years.map(y => Number(y.year_start)), 2026);
  $('newYearStart').value = maxY + 1;

  // Years list
  $('yearsList').innerHTML = STATE.years.map(y => `
    <div class="item-box">
      <div>
        <h4>Tahun Ajaran ${escHtml(y.label)} ${y.id == STATE.activeYearId ? '<span class="badge-green">Sedang Dipilih</span>' : ''}</h4>
        <p>Semester 1 (Juli–Des ${y.year_start}) &bull; Semester 2 (Jan–Juni ${y.year_end})</p>
      </div>
      <div class="btn-row">
        <button type="button" class="btn btn-soft btn-sm" onclick="selectYear(${y.id})">Gunakan Tahun Ini</button>
        ${STATE.years.length > 1 ? `<button type="button" class="btn btn-danger-outline btn-sm" onclick="deleteYear(${y.id}, '${escHtml(y.label)}')">Hapus</button>` : ''}
      </div>
    </div>
  `).join('');

  // Classes list
  $('classesList').innerHTML = STATE.classes.map(c => `
    <div class="item-box">
      <div>
        <h4>${escHtml(c.class_name)} ${c.id == STATE.activeClassId ? '<span class="badge-green">Aktif</span>' : ''}</h4>
        <p>Guru: <strong>${escHtml(c.teacher_name)}</strong> &bull; ${escHtml(c.age_group)} &bull; ${c.students.length} siswa &bull; ${escHtml(c.alokasi_waktu)}</p>
      </div>
      <div class="btn-row">
        <button type="button" class="btn btn-soft btn-sm" onclick="editClass(${c.id})">Edit Kelas</button>
        <button type="button" class="btn btn-outline btn-sm" onclick="STATE.activeClassId=${c.id}; switchTab('siswa');">Atur Siswa</button>
        ${STATE.classes.length > 1 ? `<button type="button" class="btn btn-danger-outline btn-sm" onclick="deleteClass(${c.id}, '${escHtml(c.class_name)}')">Hapus</button>` : ''}
      </div>
    </div>
  `).join('');

  renderWeeksTable();
}

$('schoolForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    await api('save_school', {
      school_name: $('schName').value.trim(),
      principal_name: $('schPrincipal').value.trim(),
      city: $('schCity').value.trim(),
      curriculum_mode: $('schCurriculum').value,
      school_tagline: $('schTagline').value.trim(),
    });
    await refreshState();
    showToast('Profil lembaga berhasil disimpan!');
  } catch (err) {
    showToast(err.message, true);
  }
});

$('addYearBtn').addEventListener('click', async () => {
  const ys = Number($('newYearStart').value);
  try {
    const res = await api('add_year', { year_start: ys, semesters: '1,2' });
    STATE.activeYearId = res.id;
    await refreshState();
    showToast(`Tahun Ajaran ${res.label} berhasil ditambahkan!`);
  } catch (err) {
    showToast(err.message, true);
  }
});

function selectYear(id) {
  STATE.activeYearId = id;
  renderAll();
  showToast('Tahun Ajaran aktif berhasil diganti.');
}

async function deleteYear(id, label) {
  if (!confirm(`Hapus Tahun Ajaran ${label}?`)) return;
  try {
    await api('delete_year', { id });
    await refreshState();
    showToast(`Tahun Ajaran ${label} dihapus.`);
  } catch (err) {
    showToast(err.message, true);
  }
}

$('openNewClassBtn').addEventListener('click', () => {
  $('classModalTitle').textContent = 'Tambah Kelas Baru';
  $('clsId').value = '';
  $('clsName').value = '';
  $('clsTeacher').value = '';
  $('clsAgeGroup').value = 'Kelompok Bermain / KB (2-3 tahun)';
  $('clsChildAge').value = '3 tahun';
  $('clsAlokasi').value = '5 hari efektif';
  $('clsInitialStudents').value = '';
  $('clsInitialStudentsWrap').classList.remove('hidden');
  openModal('classModal');
});

function editClass(id) {
  const c = STATE.classes.find(x => x.id == id);
  if (!c) return;
  $('classModalTitle').textContent = 'Edit Data Kelas';
  $('clsId').value = c.id;
  $('clsName').value = c.class_name;
  $('clsTeacher').value = c.teacher_name;
  $('clsAgeGroup').value = c.age_group;
  $('clsChildAge').value = c.child_age_label || '3 tahun';
  $('clsAlokasi').value = c.alokasi_waktu || '5 hari efektif';
  $('clsInitialStudentsWrap').classList.add('hidden');
  openModal('classModal');
}

$('classForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const id = Number($('clsId').value || 0);
  const initialRaw = $('clsInitialStudents').value;
  const initial_students = initialRaw ? initialRaw.split(/[\n,;]+/).map(s => s.trim()).filter(Boolean) : [];
  try {
    const res = await api('save_class', {
      id,
      class_name: $('clsName').value.trim(),
      teacher_name: $('clsTeacher').value.trim(),
      age_group: $('clsAgeGroup').value,
      child_age_label: $('clsChildAge').value.trim() || '3 tahun',
      alokasi_waktu: $('clsAlokasi').value,
      initial_students,
    });
    STATE.activeClassId = res.id;
    closeModal('classModal');
    await refreshState();
    showToast(id ? 'Data kelas berhasil diperbarui!' : 'Kelas baru berhasil ditambahkan!');
  } catch (err) {
    showToast(err.message, true);
  }
});

async function deleteClass(id, name) {
  if (!confirm(`Hapus kelas "${name}" beserta daftar siswanya?`)) return;
  try {
    await api('delete_class', { id });
    await refreshState();
    showToast(`Kelas "${name}" dihapus.`);
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== WEEKS OVERRIDE ====================
$('toggleWeeksBtn').addEventListener('click', () => {
  const wrap = $('weeksEditorWrap');
  const nowHidden = wrap.classList.toggle('hidden');
  $('toggleWeeksBtn').textContent = nowHidden ? 'Tampilkan Daftar 34 Pekan' : 'Sembunyikan Daftar Pekan';
});

function getEffectiveWeekMeta(weekNum) {
  const base = STATE.catalog.weeks[String(weekNum)] || {};
  const yrOv = (STATE.overrides[String(STATE.activeYearId)] || {})[String(weekNum)] || {};
  return {
    week_num: weekNum,
    semester: base.semester || (weekNum <= 18 ? 1 : 2),
    tema: yrOv.tema || base.tema || '',
    sub_tema: yrOv.sub_tema || base.sub_tema || '',
    minggu_ke: yrOv.minggu_ke || base.minggu_ke || '',
    adab_fokus: yrOv.adab_fokus || base.adab_fokus || '',
    doa_fokus: yrOv.doa_fokus || base.doa_fokus || '-',
    hadits_fokus: yrOv.hadits_fokus || base.hadits_fokus || '-',
  };
}

function renderWeeksTable() {
  const tbody = $('weeksTableBody');
  const nums = Object.keys(STATE.catalog.weeks).map(Number).sort((a, b) => a - b);
  tbody.innerHTML = nums.map(n => {
    const w = getEffectiveWeekMeta(n);
    return `
      <tr>
        <td><strong>P${String(n).padStart(2, '0')}</strong><br><span style="font-size:12px;color:var(--text-light);">Sem ${w.semester}</span></td>
        <td><strong>${escHtml(w.tema)}</strong><br><span style="color:var(--text-muted);">${escHtml(w.sub_tema)}</span></td>
        <td>${escHtml(w.minggu_ke)}</td>
        <td style="font-size:13.5px;">
          <div><strong>Adab:</strong> ${escHtml(w.adab_fokus)}</div>
          <div><strong>Doa:</strong> ${escHtml(w.doa_fokus)}</div>
          <div><strong>Hadits:</strong> ${escHtml(w.hadits_fokus)}</div>
        </td>
        <td><button type="button" class="btn btn-soft btn-sm" onclick="editWeek(${n})">Ubah</button></td>
      </tr>
    `;
  }).join('');
}

function editWeek(weekNum) {
  const w = getEffectiveWeekMeta(weekNum);
  $('weekModalTitle').textContent = `Ubah Data Pekan ${weekNum} (TA ${getActiveYear().label})`;
  $('wkNum').value = weekNum;
  $('wkTema').value = w.tema;
  $('wkSubTema').value = w.sub_tema;
  $('wkMinggu').value = w.minggu_ke;
  $('wkAdab').value = w.adab_fokus;
  $('wkDoa').value = w.doa_fokus;
  $('wkHadits').value = w.hadits_fokus;
  openModal('weekModal');
}

$('weekForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    await api('save_week', {
      year_id: STATE.activeYearId,
      week_num: Number($('wkNum').value),
      tema: $('wkTema').value.trim(),
      sub_tema: $('wkSubTema').value.trim(),
      minggu_ke: $('wkMinggu').value.trim(),
      adab_fokus: $('wkAdab').value.trim(),
      doa_fokus: $('wkDoa').value.trim(),
      hadits_fokus: $('wkHadits').value.trim(),
    });
    closeModal('weekModal');
    await refreshState();
    showToast('Data pekan berhasil disimpan!');
  } catch (err) {
    showToast(err.message, true);
  }
});

// Boot
initAuth();
