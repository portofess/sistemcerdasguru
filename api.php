<?php
require_once __DIR__ . '/includes/bootstrap.php';

$method = $_SERVER['REQUEST_METHOD'];
$action = isset($_GET['action']) ? $_GET['action'] : '';

$raw = file_get_contents('php://input');
$body = $raw ? json_decode($raw, true) : array();
if (!is_array($body)) {
    $body = array();
}

try {
    // Public auth endpoints
    if ($action === 'login' && $method === 'POST') {
        $username = strtolower(trim(isset($body['username']) ? $body['username'] : ''));
        $password = trim(isset($body['password']) ? $body['password'] : '');

        $pdo = db();
        $stmt = $pdo->prepare("SELECT * FROM users WHERE LOWER(username) = ?");
        $stmt->execute(array($username));
        $user = $stmt->fetch();

        // Accept exact password or lowercase match so CAPS LOCK (LINDA / LINDA123) works seamlessly
        if ($user && (password_verify($password, $user['password_hash']) || password_verify(strtolower($password), $user['password_hash']))) {
            $_SESSION['user_id'] = (int)$user['id'];
            $_SESSION['username'] = $user['username'];
            $_SESSION['display_name'] = $user['display_name'];
            json_out(array('ok' => true, 'user' => array('username' => $user['username'], 'display_name' => $user['display_name'])));
        }
        json_out(array('ok' => false, 'error' => 'Nama pengguna atau kata sandi salah. Gunakan username: LINDA dan sandi: LINDA123.'), 401);
    }

    if ($action === 'logout') {
        session_destroy();
        json_out(array('ok' => true));
    }

    if ($action === 'me') {
        if (!is_logged_in()) {
            json_out(array('ok' => true, 'authenticated' => false));
        }
        json_out(array(
            'ok' => true,
            'authenticated' => true,
            'user' => array('username' => $_SESSION['username'], 'display_name' => $_SESSION['display_name'])
        ));
    }

    // All endpoints below require login
    require_auth_json();
    $pdo = db();

    // Full initial state payload for the dashboard
    if ($action === 'state') {
        $school = $pdo->query("SELECT * FROM school_profile WHERE id = 1")->fetch();
        $years = $pdo->query("SELECT * FROM academic_years ORDER BY year_start ASC, id ASC")->fetchAll();
        $classes = $pdo->query("SELECT * FROM classes ORDER BY id ASC")->fetchAll();
        foreach ($classes as &$c) {
            $st = $pdo->prepare("SELECT id, name, sort_order FROM students WHERE class_id = ? ORDER BY sort_order ASC, id ASC");
            $st->execute(array($c['id']));
            $c['students'] = $st->fetchAll();
        }
        unset($c);

        $ov_rows = $pdo->query("SELECT * FROM week_overrides")->fetchAll();
        $overrides = array();
        foreach ($ov_rows as $r) {
            $yk = (string)$r['year_id'];
            if (!isset($overrides[$yk])) $overrides[$yk] = array();
            $overrides[$yk][(string)$r['week_num']] = $r;
        }

        $cat = get_catalog();
        json_out(array(
            'ok' => true,
            'school' => $school,
            'years' => $years,
            'classes' => $classes,
            'overrides' => $overrides,
            'catalog' => $cat,
        ));
    }

    // Save school profile
    if ($action === 'save_school' && $method === 'POST') {
        $school_name = trim(isset($body['school_name']) ? $body['school_name'] : '');
        $school_tagline = trim(isset($body['school_tagline']) ? $body['school_tagline'] : 'PAUD Aisyiyah');
        $principal_name = trim(isset($body['principal_name']) ? $body['principal_name'] : '');
        $city = trim(isset($body['city']) ? $body['city'] : '');
        $curriculum_mode = isset($body['curriculum_mode']) && in_array($body['curriculum_mode'], array('aisyiyah', 'ra')) ? $body['curriculum_mode'] : 'aisyiyah';

        if ($school_name === '' || $principal_name === '' || $city === '') {
            json_out(array('ok' => false, 'error' => 'Nama lembaga, nama kepala sekolah, dan kota wajib diisi.'), 400);
        }

        $stmt = $pdo->prepare("UPDATE school_profile SET school_name=?, school_tagline=?, principal_name=?, city=?, curriculum_mode=?, updated_at=CURRENT_TIMESTAMP WHERE id=1");
        $stmt->execute(array($school_name, $school_tagline, $principal_name, $city, $curriculum_mode));
        json_out(array('ok' => true));
    }

    // Add academic year
    if ($action === 'add_year' && $method === 'POST') {
        $year_start = (int)(isset($body['year_start']) ? $body['year_start'] : 0);
        if ($year_start < 2020 || $year_start > 2050) {
            json_out(array('ok' => false, 'error' => 'Masukkan tahun mulai yang valid (misal: 2027).'), 400);
        }
        $year_end = $year_start + 1;
        $label = $year_start . '/' . $year_end;
        $semesters = isset($body['semesters']) && trim($body['semesters']) !== '' ? trim($body['semesters']) : '1,2';

        $stmt = $pdo->prepare("INSERT INTO academic_years (label, year_start, year_end, semesters, is_default) VALUES (?, ?, ?, ?, 0)");
        $stmt->execute(array($label, $year_start, $year_end, $semesters));
        json_out(array('ok' => true, 'id' => (int)$pdo->lastInsertId(), 'label' => $label));
    }

    // Update semesters enabled for an academic year (e.g. add Semester 2)
    if ($action === 'update_year' && $method === 'POST') {
        $id = (int)(isset($body['id']) ? $body['id'] : 0);
        $semesters = trim(isset($body['semesters']) ? $body['semesters'] : '1,2');
        $stmt = $pdo->prepare("UPDATE academic_years SET semesters = ? WHERE id = ?");
        $stmt->execute(array($semesters, $id));
        json_out(array('ok' => true));
    }

    // Delete academic year (keep at least 1)
    if ($action === 'delete_year' && $method === 'POST') {
        $id = (int)(isset($body['id']) ? $body['id'] : 0);
        $cnt = (int)$pdo->query("SELECT COUNT(*) FROM academic_years")->fetchColumn();
        if ($cnt <= 1) {
            json_out(array('ok' => false, 'error' => 'Minimal harus ada 1 Tahun Ajaran.'), 400);
        }
        $stmt = $pdo->prepare("DELETE FROM academic_years WHERE id = ?");
        $stmt->execute(array($id));
        json_out(array('ok' => true));
    }

    // Create or update class
    if ($action === 'save_class' && $method === 'POST') {
        $id = (int)(isset($body['id']) ? $body['id'] : 0);
        $class_name = trim(isset($body['class_name']) ? $body['class_name'] : '');
        $teacher_name = trim(isset($body['teacher_name']) ? $body['teacher_name'] : '');
        $age_group = trim(isset($body['age_group']) ? $body['age_group'] : 'Kelompok Bermain / KB (2-3 tahun)');
        $child_age_label = trim(isset($body['child_age_label']) ? $body['child_age_label'] : '3 tahun');
        $alokasi_waktu = trim(isset($body['alokasi_waktu']) ? $body['alokasi_waktu'] : '5 hari efektif');

        if ($class_name === '' || $teacher_name === '') {
            json_out(array('ok' => false, 'error' => 'Nama kelas dan nama guru wajib diisi.'), 400);
        }
        list($age_short, $age_paren) = derive_age_variants($age_group);

        if ($id > 0) {
            $stmt = $pdo->prepare("UPDATE classes SET class_name=?, teacher_name=?, age_group=?, age_short=?, age_paren=?, child_age_label=?, alokasi_waktu=? WHERE id=?");
            $stmt->execute(array($class_name, $teacher_name, $age_group, $age_short, $age_paren, $child_age_label, $alokasi_waktu, $id));
            json_out(array('ok' => true, 'id' => $id));
        } else {
            $stmt = $pdo->prepare("INSERT INTO classes (class_name, teacher_name, age_group, age_short, age_paren, child_age_label, alokasi_waktu) VALUES (?, ?, ?, ?, ?, ?, ?)");
            $stmt->execute(array($class_name, $teacher_name, $age_group, $age_short, $age_paren, $child_age_label, $alokasi_waktu));
            $new_id = (int)$pdo->lastInsertId();

            // Optional initial students pasted during class creation
            if (!empty($body['initial_students']) && is_array($body['initial_students'])) {
                $insS = $pdo->prepare("INSERT INTO students (class_id, name, sort_order) VALUES (?, ?, ?)");
                $ord = 1;
                foreach ($body['initial_students'] as $nm) {
                    $nm = trim($nm);
                    if ($nm !== '') {
                        $insS->execute(array($new_id, $nm, $ord++));
                    }
                }
            }
            json_out(array('ok' => true, 'id' => $new_id));
        }
    }

    // Delete class (keep at least 1)
    if ($action === 'delete_class' && $method === 'POST') {
        $id = (int)(isset($body['id']) ? $body['id'] : 0);
        $cnt = (int)$pdo->query("SELECT COUNT(*) FROM classes")->fetchColumn();
        if ($cnt <= 1) {
            json_out(array('ok' => false, 'error' => 'Minimal harus ada 1 kelas aktif.'), 400);
        }
        $stmt = $pdo->prepare("DELETE FROM classes WHERE id = ?");
        $stmt->execute(array($id));
        json_out(array('ok' => true));
    }

    // Save entire ordered student list for a class (supports add, edit, delete, reorder, bulk paste!)
    if ($action === 'save_students' && $method === 'POST') {
        $class_id = (int)(isset($body['class_id']) ? $body['class_id'] : 0);
        $names = isset($body['students']) && is_array($body['students']) ? $body['students'] : array();
        $clean = array();
        foreach ($names as $n) {
            $t = trim($n);
            if ($t !== '') {
                $clean[] = $t;
            }
        }
        if ($class_id <= 0 || empty($clean)) {
            json_out(array('ok' => false, 'error' => 'Daftar siswa tidak boleh kosong.'), 400);
        }
        $pdo->beginTransaction();
        $pdo->prepare("DELETE FROM students WHERE class_id = ?")->execute(array($class_id));
        $ins = $pdo->prepare("INSERT INTO students (class_id, name, sort_order) VALUES (?, ?, ?)");
        foreach ($clean as $i => $nm) {
            $ins->execute(array($class_id, $nm, $i + 1));
        }
        $pdo->commit();
        json_out(array('ok' => true, 'count' => count($clean)));
    }

    // Save week override (tema / sub_tema / minggu_ke / adab / doa / hadits)
    if ($action === 'save_week' && $method === 'POST') {
        $year_id = (int)(isset($body['year_id']) ? $body['year_id'] : 0);
        $week_num = (int)(isset($body['week_num']) ? $body['week_num'] : 0);
        if ($year_id <= 0 || $week_num < 1 || $week_num > 40) {
            json_out(array('ok' => false, 'error' => 'Data pekan tidak valid.'), 400);
        }
        $stmt = $pdo->prepare("
            INSERT INTO week_overrides (year_id, week_num, tema, sub_tema, minggu_ke, adab_fokus, doa_fokus, hadits_fokus)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(year_id, week_num) DO UPDATE SET
                tema = excluded.tema,
                sub_tema = excluded.sub_tema,
                minggu_ke = excluded.minggu_ke,
                adab_fokus = excluded.adab_fokus,
                doa_fokus = excluded.doa_fokus,
                hadits_fokus = excluded.hadits_fokus
        ");
        $stmt->execute(array(
            $year_id,
            $week_num,
            trim(isset($body['tema']) ? $body['tema'] : ''),
            trim(isset($body['sub_tema']) ? $body['sub_tema'] : ''),
            trim(isset($body['minggu_ke']) ? $body['minggu_ke'] : ''),
            trim(isset($body['adab_fokus']) ? $body['adab_fokus'] : ''),
            trim(isset($body['doa_fokus']) ? $body['doa_fokus'] : ''),
            trim(isset($body['hadits_fokus']) ? $body['hadits_fokus'] : ''),
        ));
        json_out(array('ok' => true));
    }

    json_out(array('ok' => false, 'error' => 'Aksi tidak dikenal.'), 404);

} catch (Exception $e) {
    json_out(array('ok' => false, 'error' => $e->getMessage()), 500);
}
