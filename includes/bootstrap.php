<?php
// Core bootstrap, SQLite DB initialization, auth helpers & document generation bridge (PHP 7.4+)

if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

define('APP_ROOT', dirname(__DIR__));
define('DATA_DIR', APP_ROOT . DIRECTORY_SEPARATOR . 'data');
define('STORAGE_DIR', APP_ROOT . DIRECTORY_SEPARATOR . 'storage');
define('TPL_DIR', STORAGE_DIR . DIRECTORY_SEPARATOR . 'templates');
define('CACHE_DIR', STORAGE_DIR . DIRECTORY_SEPARATOR . 'cache');
define('ENGINE_DIR', APP_ROOT . DIRECTORY_SEPARATOR . 'engine');
define('DB_PATH', DATA_DIR . DIRECTORY_SEPARATOR . 'portal.sqlite');
define('PYTHON_EXE', 'C:\\Users\\user\\AppData\\Roaming\\uv\\python\\cpython-3.15-windows-x86_64-none\\python.exe');
define('UV_EXE', 'C:\\Users\\user\\.local\\bin\\uv.exe');

function ensure_dirs() {
    foreach (array(DATA_DIR, STORAGE_DIR, CACHE_DIR) as $d) {
        if (!is_dir($d)) {
            @mkdir($d, 0775, true);
        }
    }
}

function db() {
    static $pdo = null;
    if ($pdo !== null) {
        return $pdo;
    }
    ensure_dirs();
    $pdo = new PDO('sqlite:' . DB_PATH);
    $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    $pdo->setAttribute(PDO::ATTR_DEFAULT_FETCH_MODE, PDO::FETCH_ASSOC);
    $pdo->exec('PRAGMA foreign_keys = ON;');
    init_schema_and_seed($pdo);
    return $pdo;
}

function init_schema_and_seed(PDO $pdo) {
    $pdo->exec("
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS school_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            school_name TEXT NOT NULL,
            school_tagline TEXT NOT NULL DEFAULT 'PAUD Aisyiyah',
            principal_name TEXT NOT NULL,
            city TEXT NOT NULL,
            curriculum_mode TEXT NOT NULL DEFAULT 'aisyiyah',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS academic_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL,
            year_start INTEGER NOT NULL,
            year_end INTEGER NOT NULL,
            semesters TEXT NOT NULL DEFAULT '1,2',
            is_default INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_name TEXT NOT NULL,
            teacher_name TEXT NOT NULL,
            age_group TEXT NOT NULL,
            age_short TEXT NOT NULL,
            age_paren TEXT NOT NULL,
            child_age_label TEXT NOT NULL DEFAULT '3 tahun',
            alokasi_waktu TEXT NOT NULL DEFAULT '5 hari efektif',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS week_overrides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            week_num INTEGER NOT NULL,
            tema TEXT DEFAULT '',
            sub_tema TEXT DEFAULT '',
            minggu_ke TEXT DEFAULT '',
            adab_fokus TEXT DEFAULT '',
            doa_fokus TEXT DEFAULT '',
            hadits_fokus TEXT DEFAULT '',
            UNIQUE(year_id, week_num),
            FOREIGN KEY (year_id) REFERENCES academic_years(id) ON DELETE CASCADE
        );
    ");

    // Seed default user: LINDA / LINDA123 (case-insensitive login handled cleanly)
    $cnt = (int)$pdo->query("SELECT COUNT(*) FROM users")->fetchColumn();
    if ($cnt === 0) {
        $stmt = $pdo->prepare("INSERT INTO users (username, display_name, password_hash) VALUES (?, ?, ?)");
        $stmt->execute(array('linda', 'Ibu Linda', password_hash('linda123', PASSWORD_DEFAULT)));
    }

    // Seed school profile
    $cnt = (int)$pdo->query("SELECT COUNT(*) FROM school_profile")->fetchColumn();
    if ($cnt === 0) {
        $stmt = $pdo->prepare("INSERT INTO school_profile (id, school_name, school_tagline, principal_name, city, curriculum_mode) VALUES (1, ?, ?, ?, ?, ?)");
        $stmt->execute(array('KB Al Muawwanah', 'PAUD Aisyiyah', 'Ita Wahyu Lestari, S.Pd.I.', 'Mertoyudan', 'aisyiyah'));
    }

    // Seed default academic year 2026/2027
    $cnt = (int)$pdo->query("SELECT COUNT(*) FROM academic_years")->fetchColumn();
    if ($cnt === 0) {
        $stmt = $pdo->prepare("INSERT INTO academic_years (label, year_start, year_end, semesters, is_default) VALUES (?, ?, ?, ?, 1)");
        $stmt->execute(array('2026/2027', 2026, 2027, '1,2'));
    }

    // Seed 2 real classes + student rosters ready out of the box
    $cnt = (int)$pdo->query("SELECT COUNT(*) FROM classes")->fetchColumn();
    if ($cnt === 0) {
        $insC = $pdo->prepare("INSERT INTO classes (class_name, teacher_name, age_group, age_short, age_paren, child_age_label, alokasi_waktu) VALUES (?, ?, ?, ?, ?, ?, ?)");
        $insS = $pdo->prepare("INSERT INTO students (class_id, name, sort_order) VALUES (?, ?, ?)");

        // Class 1: KB 2-3 Tahun (Bu Siti Nurojiyah, S.H.) - 14 siswa
        $insC->execute(array(
            'KB 2–3 Tahun (Bu Siti Nurojiyah)',
            'Siti Nurojiyah, S.H.',
            'Kelompok Bermain / KB (2-3 tahun)',
            'KB (2-3 tahun)',
            'Kelompok Bermain (2-3 tahun)',
            '3 tahun',
            '5 hari efektif'
        ));
        $c1 = (int)$pdo->lastInsertId();
        $s1 = array('Alam','Gaffi','Satria','Arash','Khai','Nadzim','Arsyila','Aya','Zeta','Gween','Shashika','Leon','Daisha','Ghatfaan');
        foreach ($s1 as $idx => $nm) {
            $insS->execute(array($c1, $nm, $idx + 1));
        }

        // Class 2: KB 3-4 Tahun (Bu Linda Rizky) - 15 siswa
        $insC->execute(array(
            'KB 3–4 Tahun (Bu Linda Rizky)',
            'Linda Rizky Tri Untari, S.Pd.',
            'Kelompok Bermain / KB (3-4 tahun)',
            'KB (3-4 tahun)',
            'Kelompok Bermain (3-4 tahun)',
            '3 tahun 8 bulan',
            '5 hari efektif'
        ));
        $c2 = (int)$pdo->lastInsertId();
        $s2 = array('Kafa','Jessen','Zizi','Sheon','Azka','Qina','Aksa','Ashraf','Olivia','El','Ikhwan','Elzio','Ghifari','Langit','Eren');
        foreach ($s2 as $idx => $nm) {
            $insS->execute(array($c2, $nm, $idx + 1));
        }
    }
}

function is_logged_in() {
    return !empty($_SESSION['user_id']);
}

function require_auth_json() {
    if (!is_logged_in()) {
        http_response_code(401);
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode(array('ok' => false, 'error' => 'Silakan masuk (login) terlebih dahulu.'));
        exit;
    }
}

function json_out($data, $status = 200) {
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

function get_catalog() {
    static $cat = null;
    if ($cat === null) {
        $path = TPL_DIR . DIRECTORY_SEPARATOR . 'catalog.json';
        $cat = json_decode(file_get_contents($path), true);
    }
    return $cat;
}

function derive_age_variants($age_group) {
    // e.g. "Kelompok Bermain / KB (2-3 tahun)" -> age_short="KB (2-3 tahun)", age_paren="Kelompok Bermain (2-3 tahun)"
    if (preg_match('/^(.+?)\s*\/\s*(.+)$/', $age_group, $m)) {
        $left = trim($m[1]);
        $right = trim($m[2]);
        $paren = '';
        if (preg_match('/(\([^)]+\))/', $right, $pm)) {
            $paren = ' ' . $pm[1];
        }
        return array($right, $left . $paren);
    }
    return array($age_group, $age_group);
}

function slugify_filename($str) {
    $s = preg_replace('/[^A-Za-z0-9]+/', '-', trim($str));
    return trim($s, '-');
}

function build_generation_config($class_id, $year_id) {
    $pdo = db();
    $school = $pdo->query("SELECT * FROM school_profile WHERE id = 1")->fetch();

    $stmt = $pdo->prepare("SELECT * FROM academic_years WHERE id = ?");
    $stmt->execute(array($year_id));
    $year = $stmt->fetch();
    if (!$year) {
        $year = $pdo->query("SELECT * FROM academic_years ORDER BY is_default DESC, id ASC LIMIT 1")->fetch();
    }

    $stmt = $pdo->prepare("SELECT * FROM classes WHERE id = ?");
    $stmt->execute(array($class_id));
    $cls = $stmt->fetch();
    if (!$cls) {
        $cls = $pdo->query("SELECT * FROM classes ORDER BY id ASC LIMIT 1")->fetch();
    }

    $stmt = $pdo->prepare("SELECT name FROM students WHERE class_id = ? ORDER BY sort_order ASC, id ASC");
    $stmt->execute(array($cls['id']));
    $students = array();
    foreach ($stmt->fetchAll() as $row) {
        $students[] = $row['name'];
    }
    if (empty($students)) {
        $students = array('Murid 1');
    }

    $stmt = $pdo->prepare("SELECT * FROM week_overrides WHERE year_id = ?");
    $stmt->execute(array($year['id']));
    $overrides = array();
    foreach ($stmt->fetchAll() as $row) {
        $overrides[(string)$row['week_num']] = array(
            'tema' => $row['tema'],
            'sub_tema' => $row['sub_tema'],
            'minggu_ke' => $row['minggu_ke'],
            'adab_fokus' => $row['adab_fokus'],
            'doa_fokus' => $row['doa_fokus'],
            'hadits_fokus' => $row['hadits_fokus'],
        );
    }

    return array(
        'school_name' => $school['school_name'],
        'school_tagline' => $school['school_tagline'],
        'principal_name' => $school['principal_name'],
        'city' => $school['city'],
        'curriculum_mode' => $school['curriculum_mode'],
        'year_id' => (int)$year['id'],
        'year_label' => $year['label'],
        'year_start' => (int)$year['year_start'],
        'year_end' => (int)$year['year_end'],
        'class_id' => (int)$cls['id'],
        'class_name' => $cls['class_name'],
        'teacher_name' => $cls['teacher_name'],
        'age_group' => $cls['age_group'],
        'age_short' => $cls['age_short'],
        'age_paren' => $cls['age_paren'],
        'child_age_label' => $cls['child_age_label'],
        'alokasi_waktu' => $cls['alokasi_waktu'],
        'students' => $students,
        'week_overrides' => (object)$overrides,
    );
}

function nice_output_filename($template_file, $cfg, $ext = 'docx') {
    $base = preg_replace('/\.docx$/i', '', $template_file);
    $base = preg_replace('/_KPM_Alia_Grafika$/i', '', $base);
    $school_slug = strtoupper(slugify_filename($cfg['school_name']));
    $age_slug = slugify_filename($cfg['age_short']);
    $base = preg_replace('/RA[-_]CAHAYA[-_]CINTA/i', $school_slug, $base);
    $base = preg_replace('/KB-\d-\d/i', $age_slug, $base);
    // Zero-pad P1..P9 -> P01..P09 for clean sorting
    $base = preg_replace_callback('/_P(\d)_/', function($m) {
        return '_P0' . $m[1] . '_';
    }, $base);
    // Shift year in filename if needed
    if ((int)$cfg['year_start'] !== 2026) {
        $base = str_replace('2027', '__YE__', $base);
        $base = str_replace('2026', (string)$cfg['year_start'], $base);
        $base = str_replace('__YE__', (string)$cfg['year_end'], $base);
    }
    return $base . '.' . $ext;
}

function run_python_generator($cfg, $tasks) {
    ensure_dirs();
    $job_file = CACHE_DIR . DIRECTORY_SEPARATOR . 'job_' . uniqid('', true) . '.json';
    file_put_contents($job_file, json_encode(array('config' => $cfg, 'tasks' => $tasks), JSON_UNESCAPED_UNICODE));

    $script = ENGINE_DIR . DIRECTORY_SEPARATOR . 'generate_doc.py';
    if (file_exists(PYTHON_EXE)) {
        $cmd = '"' . PYTHON_EXE . '" "' . $script . '" "' . $job_file . '" 2>&1';
    } elseif (file_exists(UV_EXE)) {
        $cmd = '"' . UV_EXE . '" run python "' . $script . '" "' . $job_file . '" 2>&1';
    } else {
        $cmd = 'python "' . $script . '" "' . $job_file . '" 2>&1';
    }

    $output = array();
    $code = 0;
    exec($cmd, $output, $code);
    @unlink($job_file);

    if ($code !== 0) {
        throw new Exception('Gagal memproses dokumen Word: ' . implode("\n", $output));
    }
    return true;
}

function run_pdf_converter($pdf_jobs) {
    if (empty($pdf_jobs)) {
        return true;
    }
    ensure_dirs();
    $job_file = CACHE_DIR . DIRECTORY_SEPARATOR . 'pdfjob_' . uniqid('', true) . '.json';
    file_put_contents($job_file, json_encode($pdf_jobs, JSON_UNESCAPED_UNICODE));

    $ps = ENGINE_DIR . DIRECTORY_SEPARATOR . 'convert_pdf.ps1';
    $cmd = 'powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' . $ps . '" -JobsJsonPath "' . $job_file . '" 2>&1';

    $output = array();
    $code = 0;
    exec($cmd, $output, $code);
    @unlink($job_file);

    if ($code !== 0) {
        throw new Exception('Gagal mengonversi ke PDF: ' . implode("\n", $output));
    }
    return true;
}
