<?php
require_once __DIR__ . '/includes/bootstrap.php';

if (!is_logged_in()) {
    http_response_code(401);
    header('Content-Type: text/plain; charset=utf-8');
    echo 'Sesi login telah habis. Silakan login kembali di halaman utama.';
    exit;
}

@set_time_limit(600);
@ini_set('memory_limit', '512M');

$action   = isset($_GET['action']) ? $_GET['action'] : 'file'; // file | folder | all
$format   = isset($_GET['format']) && $_GET['format'] === 'pdf' ? 'pdf' : 'docx';
$class_id = (int)(isset($_GET['class_id']) ? $_GET['class_id'] : 0);
$year_id  = (int)(isset($_GET['year_id']) ? $_GET['year_id'] : 0);
$semester = (isset($_GET['semester']) && $_GET['semester'] === '2') ? '2' : '1';
$module   = isset($_GET['module']) ? trim($_GET['module']) : '';
$file     = isset($_GET['file']) ? trim($_GET['file']) : '';

try {
    $cfg = build_generation_config($class_id, $year_id);
    $cat = get_catalog();

    if (!isset($cat['semesters'][$semester])) {
        throw new Exception('Semester tidak ditemukan.');
    }

    // Hash key for deterministic caching (automatically invalidates on ANY config/student/override edit)
    $cfg_hash = substr(md5(json_encode($cfg) . '|sem' . $semester), 0, 14);
    $batch_dir = CACHE_DIR . DIRECTORY_SEPARATOR . $cfg_hash . '_sem' . $semester;
    if (!is_dir($batch_dir)) {
        @mkdir($batch_dir, 0775, true);
    }

    // Collect target entries
    $entries_to_build = array();
    if ($action === 'file') {
        if (!isset($cat['semesters'][$semester][$module])) {
            throw new Exception('Folder modul tidak ditemukan.');
        }
        foreach ($cat['semesters'][$semester][$module] as $entry) {
            if ($entry['template_file'] === $file) {
                $entries_to_build[] = array('module' => $module, 'entry' => $entry);
                break;
            }
        }
        if (empty($entries_to_build)) {
            throw new Exception('File tidak ditemukan di modul ini.');
        }
    } elseif ($action === 'folder') {
        if (!isset($cat['semesters'][$semester][$module])) {
            throw new Exception('Folder modul tidak ditemukan.');
        }
        foreach ($cat['semesters'][$semester][$module] as $entry) {
            $entries_to_build[] = array('module' => $module, 'entry' => $entry);
        }
    } elseif ($action === 'all') {
        foreach ($cat['semesters'][$semester] as $mcode => $flist) {
            foreach ($flist as $entry) {
                $entries_to_build[] = array('module' => $mcode, 'entry' => $entry);
            }
        }
    } else {
        throw new Exception('Mode unduhan tidak valid.');
    }

    // 1. Generate any missing .docx files in a single Python call
    $docx_tasks = array();
    $resolved = array();
    foreach ($entries_to_build as $item) {
        $mcode = $item['module'];
        $entry = $item['entry'];
        $out_docx_name = nice_output_filename($entry['template_file'], $cfg, 'docx');
        $out_pdf_name  = nice_output_filename($entry['template_file'], $cfg, 'pdf');

        $docx_path = $batch_dir . DIRECTORY_SEPARATOR . 'docx' . DIRECTORY_SEPARATOR . $mcode . DIRECTORY_SEPARATOR . $out_docx_name;
        $pdf_path  = $batch_dir . DIRECTORY_SEPARATOR . 'pdf'  . DIRECTORY_SEPARATOR . $mcode . DIRECTORY_SEPARATOR . $out_pdf_name;

        if (!file_exists($docx_path)) {
            $docx_tasks[] = array(
                'module' => $mcode,
                'semester' => (int)$semester,
                'template_file' => $entry['template_file'],
                'week_num' => $entry['week_num'],
                'out_path' => $docx_path,
            );
        }
        $resolved[] = array(
            'module' => $mcode,
            'docx_name' => $out_docx_name,
            'pdf_name' => $out_pdf_name,
            'docx_path' => $docx_path,
            'pdf_path' => $pdf_path,
        );
    }

    if (!empty($docx_tasks)) {
        run_python_generator($cfg, $docx_tasks);
    }

    // 2. If PDF requested, batch-convert any missing PDFs in ONE Word COM session
    if ($format === 'pdf') {
        $pdf_jobs = array();
        foreach ($resolved as $r) {
            if (!file_exists($r['pdf_path'])) {
                $pdf_jobs[] = array('docx' => $r['docx_path'], 'pdf' => $r['pdf_path']);
            }
        }
        if (!empty($pdf_jobs)) {
            run_pdf_converter($pdf_jobs);
        }
    }

    // 3. Stream download
    if ($action === 'file') {
        $r = $resolved[0];
        $target_path = ($format === 'pdf') ? $r['pdf_path'] : $r['docx_path'];
        $target_name = ($format === 'pdf') ? $r['pdf_name'] : $r['docx_name'];
        $mime = ($format === 'pdf')
            ? 'application/pdf'
            : 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';

        if (!file_exists($target_path)) {
            throw new Exception('Berkas hasil tidak ditemukan setelah proses generate.');
        }

        header('Content-Type: ' . $mime);
        header('Content-Disposition: attachment; filename="' . $target_name . '"');
        header('Content-Length: ' . filesize($target_path));
        header('Cache-Control: no-store');
        readfile($target_path);
        exit;
    }

    // Folder or Full Semester -> package clean ZIP
    $school_slug = slugify_filename($cfg['school_name']);
    $class_slug  = slugify_filename($cfg['age_short']);
    $ta_slug     = $cfg['year_start'] . '-' . $cfg['year_end'];
    $fmt_tag     = strtoupper($format);

    if ($action === 'folder') {
        $zip_name = $module . '_' . $school_slug . '_' . $class_slug . '_Sem-' . $semester . '_TA-' . $ta_slug . '_' . $fmt_tag . '.zip';
    } else {
        $zip_name = 'Perangkat-Lengkap_' . $school_slug . '_' . $class_slug . '_Semester-' . $semester . '_TA-' . $ta_slug . '_' . $fmt_tag . '.zip';
    }

    $zip_path = $batch_dir . DIRECTORY_SEPARATOR . $zip_name;
    $za = new ZipArchive();
    if ($za->open($zip_path, ZipArchive::CREATE | ZipArchive::OVERWRITE) !== true) {
        throw new Exception('Gagal membuat arsip ZIP.');
    }

    foreach ($resolved as $r) {
        $src = ($format === 'pdf') ? $r['pdf_path'] : $r['docx_path'];
        $fn  = ($format === 'pdf') ? $r['pdf_name'] : $r['docx_name'];
        if (file_exists($src)) {
            $arcname = ($action === 'all') ? ($r['module'] . '/' . $fn) : $fn;
            $za->addFile($src, $arcname);
        }
    }
    $za->close();

    header('Content-Type: application/zip');
    header('Content-Disposition: attachment; filename="' . $zip_name . '"');
    header('Content-Length: ' . filesize($zip_path));
    header('Cache-Control: no-store');
    readfile($zip_path);
    exit;

} catch (Exception $e) {
    http_response_code(500);
    header('Content-Type: text/plain; charset=utf-8');
    echo 'Terjadi kendala: ' . $e->getMessage();
    exit;
}
