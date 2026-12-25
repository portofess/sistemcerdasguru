#!/usr/bin/env python3
"""
Universal OOXML Word Generator for Sistem Cerdas Guru PAUD/TK.
Preserves 100% of original Word styles, themes, Arabic harakat, borders, and layout
while dynamically personalizing all 15 module folders for any school, class, year,
semester, student roster, and weekly theme overrides.
"""
import io
import json
import os
import random
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL_ROOT = os.path.join(APP_ROOT, 'storage', 'templates')
P12_MASTER = os.path.join(TPL_ROOT, 'p12_keagamaan_master.docx')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

P12_DOAS = [
    (1, 'Doa Sebelum Belajar', '3F9BDFD6', '27710693'),
    (2, 'Doa Sebelum Makan', '65E6D87C', '44AF4123'),
    (3, 'Doa Sesudah Makan', '32152005', '38739A66'),
    (4, 'Doa untuk Kedua Orang Tua', '2FB34E81', '4DDC5046'),
    (5, 'Doa Sebelum Tidur', '48BD24DB', '1403DF73'),
    (6, 'Doa Bangun Tidur', '710A298C', '476954AC'),
]

OLD_STUDENT_NAMES = [
    'Kafa', 'Jessen', 'Zizi', 'Sheon', 'Azka', 'Qina', 'Aksa', 'Ashraf',
    'Olivia', 'El', 'Ikhwan', 'Elzio', 'Ghifari', 'Langit', 'Eren',
    'Faiz', 'Aisyah',
]

P05_ANEKDOT_TEMPLATE = [
    ('Senin 17 Agustus 2026 — {nm}', '{nm} menirukan gerakan shalat dan doa lalu hormat pada bendera tanpa diminta.'),
    ('Selasa 18 Agustus 2026 — {nm}', '{nm} memilih peran penyanyi dan mengajak teman menyiapkan shalawat.'),
    ('Rabu 19 Agustus 2026 — {nm}', "{nm} merespon pertanyaan dengan santun dan bertanya 'siapa pembawa bendera?'."),
    ('Kamis 20 Agustus 2026 — {nm}', "{nm} menandai tahap 'hari ini' pada papan urutan."),
]

P05_HK_TEMPLATE = [
    ('Senin, 17 Agustus 2026 — {nm}', '{nm} membuat gambar bendera merah putih dan menirukan gerakan shalat serta doa syukur atas kemerdekaan, menunjukkan ia mulai meniru praktik ibadah Islam sederhana sebagai wujud syukur.'),
    ('Selasa, 18 Agustus 2026 — {nm}', '{nm} membuat properti bendera bersama kelompoknya serta memilih peran pembawa bendera dan mengajak teman berlatih, menunjukkan ia mampu menghubungkan minat dan kontribusinya dengan teman.'),
    ('Rabu, 19 Agustus 2026 — {nm}', '{nm} membuat gambar barisan upacara dan menjelaskan idenya dalam percakapan dua arah dengan tutur kata yang santun (husnul kalam), menunjukkan ia mampu mengomunikasikan pikiran dan perasaannya.'),
    ('Kamis, 20 Agustus 2026 — {nm}', 'Buku lini masa buatan {nm} menyusun gambar tahap latihan upacara beserta waktu shalat secara berurutan kemarin, hari ini, dan besok, menunjukkan ia mengenal urutan kejadian.'),
]


def get_para_text(xml_frag: str) -> str:
    return ''.join(re.findall(r'<w:t(?:\s[^>]*)?>(.*?)</w:t>', xml_frag, re.DOTALL))


def unescape_xml(s: str) -> str:
    return (
        s.replace('&amp;', '&')
         .replace('&lt;', '<')
         .replace('&gt;', '>')
         .replace('&quot;', '"')
         .replace('&apos;', "'")
    )


def replace_word_exact(text: str, old_word: str, new_word: str) -> str:
    return re.sub(r'\b' + re.escape(old_word) + r'\b', lambda _: new_word, text)


def shift_years(text: str, year_start: int, year_end: int) -> str:
    if year_start == 2026 and year_end == 2027:
        return text
    # Protect regulatory references like "Permendikdasmen 1/2026"
    text = text.replace('1/2026', '__REG_1_2026__')
    text = text.replace('2026/2027', f'__TA_REPL__')
    text = re.sub(r'\b2027\b', '__Y_END__', text)
    text = re.sub(r'\b2026\b', '__Y_START__', text)
    text = text.replace('__TA_REPL__', f'{year_start}/{year_end}')
    text = text.replace('__Y_END__', str(year_end))
    text = text.replace('__Y_START__', str(year_start))
    text = text.replace('__REG_1_2026__', '1/2026')
    return text


def rebuild_single_style_para(p_xml: str, new_text: str, fallback_rpr: str = '') -> str:
    open_m = re.match(r'<w:p\b[^>]*>', p_xml)
    if not open_m:
        return p_xml
    p_open = open_m.group(0)
    ppr_m = re.search(r'<w:pPr>.*?</w:pPr>', p_xml, re.DOTALL)
    ppr = ppr_m.group(0) if ppr_m else ''
    rpr = ''
    r_m = re.search(r'<w:r\b[^>]*>(?:<w:rPr>.*?</w:rPr>)?', p_xml, re.DOTALL)
    if r_m:
        sub = re.search(r'<w:rPr>.*?</w:rPr>', r_m.group(0), re.DOTALL)
        if sub:
            rpr = sub.group(0)
    if not rpr and fallback_rpr:
        rpr = fallback_rpr
    space_attr = ' xml:space="preserve"' if (new_text.startswith(' ') or new_text.endswith(' ')) else ''
    return f'{p_open}{ppr}<w:r>{rpr}<w:t{space_attr}>{escape(new_text)}</w:t></w:r></w:p>'


def replace_para_by_id(xml_str: str, para_id: str, new_para_xml: str) -> str:
    pattern = re.compile(rf'<w:p\b[^>]*w14:paraId="{re.escape(para_id)}"[^>]*>.*?</w:p>', re.DOTALL)
    return pattern.sub(lambda _: new_para_xml, xml_str, count=1)


def split_top_level_elements(xml_str: str):
    body_start_m = re.search(r'<w:body\b[^>]*>', xml_str)
    body_end_idx = xml_str.rfind('</w:body>')
    prefix = xml_str[:body_start_m.end()]
    inner = xml_str[body_start_m.end():body_end_idx]
    suffix = xml_str[body_end_idx:]

    children = []
    pos = 0
    n = len(inner)
    tag_re = re.compile(r'<(/?)([A-Za-z0-9_:-]+)(?:\s[^>]*)?(/?)>')
    while pos < n:
        m = tag_re.search(inner, pos)
        if not m:
            if inner[pos:].strip():
                children.append(inner[pos:])
            break
        if m.start() > pos:
            if children:
                children[-1] += inner[pos:m.start()]
            else:
                prefix += inner[pos:m.start()]
        is_close, tag_name, is_self = m.group(1), m.group(2), m.group(3)
        if is_close:
            raise ValueError(f'Unexpected closing tag </{tag_name}>')
        if is_self:
            children.append(m.group(0))
            pos = m.end()
            continue
        depth = 1
        scan = m.end()
        while depth > 0:
            m2 = tag_re.search(inner, scan)
            if not m2:
                raise ValueError(f'Unclosed tag <{tag_name}>')
            if m2.group(2) == tag_name:
                if m2.group(1):
                    depth -= 1
                elif not m2.group(3):
                    depth += 1
            scan = m2.end()
        children.append(inner[m.start():scan])
        pos = scan
    return prefix, children, suffix


def split_rows(tbl_xml: str):
    rows = list(re.finditer(r'<w:tr\b[^>]*>.*?</w:tr>', tbl_xml, re.DOTALL))
    if not rows:
        return tbl_xml, [], ''
    return tbl_xml[:rows[0].start()], [r.group(0) for r in rows], tbl_xml[rows[-1].end():]


def split_cells(tr_xml: str):
    cells = list(re.finditer(r'<w:tc\b[^>]*>.*?</w:tc>', tr_xml, re.DOTALL))
    if not cells:
        return tr_xml, [], ''
    return tr_xml[:cells[0].start()], [c.group(0) for c in cells], tr_xml[cells[-1].end():]


def replace_only_p_in_cell(tc_xml: str, fn) -> str:
    ps = list(re.finditer(r'<w:p\b[^>]*>.*?</w:p>', tc_xml, re.DOTALL))
    if len(ps) != 1:
        # fallback: replace first paragraph
        if not ps:
            return tc_xml
    m = ps[0]
    return tc_xml[:m.start()] + fn(m.group(0)) + tc_xml[m.end():]


def set_tcw(tc_xml: str, w: int) -> str:
    return re.sub(r'(<w:tcW\b[^>]*w:w=")\d+(")', lambda m: f'{m.group(1)}{w}{m.group(2)}', tc_xml, count=1)


def strip_para_id(xml_frag: str) -> str:
    return re.sub(r'\s+w14:(?:paraId|textId)="[^"]*"', '', xml_frag)


def clean_school_and_global_text(text: str, cfg: dict) -> str:
    school = cfg['school_name']
    school_upper = school.upper()
    principal = cfg['principal_name']
    teacher = cfg['teacher_name']
    city = cfg['city']
    age_full = cfg['age_group']          # e.g. "Kelompok Bermain / KB (2-3 tahun)"
    age_short = cfg['age_short']         # e.g. "KB (2-3 tahun)"
    age_paren = cfg['age_paren']         # e.g. "Kelompok Bermain (2-3 tahun)"
    alokasi = cfg['alokasi_waktu']       # e.g. "5 hari efektif"
    ystart = int(cfg['year_start'])
    yend = int(cfg['year_end'])
    curr = cfg.get('curriculum_mode', 'aisyiyah')

    # School names & duplicated patterns
    text = text.replace('RA Cahaya Cinta — Komunitas PAUD Menggembirakan', school)
    text = text.replace('KOMUNITAS PAUD MENGGEMBIRAKAN  ·  RA CAHAYA CINTA', school_upper)
    text = text.replace('an Inspiring Education  —  Takalar, Sulawesi Selatan', city)
    text = text.replace('RA Cahaya Cinta  ·  RA Cahaya Cinta', school)
    text = text.replace('RA Cahaya Cinta · RA Cahaya Cinta', school)
    text = text.replace('RA Cahaya Cinta — RA Cahaya Cinta', school)
    text = text.replace('RA Cahaya Cinta RA Cahaya Cinta', school)
    text = text.replace('KB Al Muawwanah KB Al Muawwanah', school)
    text = text.replace('KB Al MuawwanahKB Al Muawwanah', school)
    text = text.replace('RA CAHAYA CINTA', school_upper)
    text = text.replace('RA Cahaya Cinta', school)
    text = text.replace('KB AL MUAWWANAH', school_upper)
    text = text.replace('KB Al Muawwanah', school)
    text = text.replace('Komunitas PAUD Menggembirakan', cfg.get('school_tagline', 'PAUD / Kelompok Bermain'))
    text = text.replace('ASESMEN KHAS RA', f'ASESMEN KHAS {school_upper}')

    # People & City
    text = text.replace('Hj. Sitti Khadijah, S.Pd.I.', principal)
    text = text.replace('Ita Wahyu Lestari, S.Pd.I.', principal)
    text = text.replace('Nama Guru Kelas', teacher)
    text = text.replace('Linda Rizky Tri Untari, S.Pd.', teacher)
    text = text.replace('Linda Rizky Tri Untari', teacher)
    text = text.replace('Takalar', city)
    text = text.replace('Mertoyudan', city)
    text = text.replace('Kepala Madrasah', f'Kepala {school}')

    # Age groups & allocation
    for old_full in ['Kelompok Bermain / KB (3-4 tahun)', 'Kelompok Bermain / KB (2-3 tahun)']:
        text = text.replace(old_full, age_full)
    for old_paren in ['Kelompok Bermain (3-4 tahun)', 'Kelompok Bermain (2-3 tahun)']:
        text = text.replace(old_paren, age_paren)
    for old_short in ['KB (3-4 tahun)', 'KB (2-3 tahun)']:
        text = text.replace(old_short, age_short)
    text = text.replace('5-6 hari efektif', alokasi)
    text = text.replace('5 hari efektif', alokasi)

    # Curriculum references
    if curr == 'aisyiyah':
        text = text.replace(
            'KMA 1503/2025 tentang Kurikulum Berbasis Cinta pada RA | SK Dirjen Pendis 6077/2025 tentang Kurikulum Operasional RA (Panca Cinta & Matriks Materi Pokok) | ',
            ''
        )
        if 'Permendikdasmen 1/2026 tentang Standar Proses | Peta Tema' in text and 'PAUD Aisyiyah' not in text:
            text = text.replace(
                'Permendikdasmen 1/2026 tentang Standar Proses | Peta Tema',
                'Permendikdasmen 1/2026 tentang Standar Proses | Buku Panduan Kurikulum PAUD Aisyiyah Divisi PAUD Aisyiyah 2024 | Peta Tema'
            )

    # Academic Year shifting
    text = shift_years(text, ystart, yend)
    return text


def apply_global_text_replacements(xml_str: str, cfg: dict) -> str:
    """Safely apply text replacements across every <w:p> without losing multi-run styling when possible."""
    def proc_p(m):
        p_xml = m.group(0)
        full = unescape_xml(get_para_text(p_xml))
        if not full.strip():
            return p_xml
        updated = clean_school_and_global_text(full, cfg)
        if updated == full:
            return p_xml

        # Check if all <w:t> runs have identical <w:rPr> -> rebuild cleanly; otherwise replace per <w:t>
        rprs = re.findall(r'<w:r\b[^>]*>(<w:rPr>.*?</w:rPr>)?', p_xml, re.DOTALL)
        unique_rprs = set(rprs)
        if len(unique_rprs) <= 1 and '<w:br' not in p_xml and '<w:drawing' not in p_xml and '<w:tab' not in p_xml:
            return rebuild_single_style_para(p_xml, updated)

        # Multi-style paragraph (e.g. bold label + normal value): replace inside each <w:t> individually
        def repl_t(tm):
            t_open, t_body = tm.group(1), tm.group(2)
            dec = unescape_xml(t_body)
            new_dec = clean_school_and_global_text(dec, cfg)
            return f'{t_open}{escape(new_dec)}</w:t>'

        out_p = re.sub(r'(<w:t(?:\s[^>]*)?>)(.*?)</w:t>', repl_t, p_xml, flags=re.DOTALL)
        # If a phrase was split across runs and still has old string, collapse only the runs cleanly
        if any(k in unescape_xml(get_para_text(out_p)) for k in ['RA Cahaya Cinta', 'Hj. Sitti Khadijah', 'Nama Guru Kelas', 'Linda Rizky', 'Takalar', 'Mertoyudan']) and cfg['school_name'] != 'RA Cahaya Cinta':
            if '<w:br' not in p_xml and '<w:drawing' not in p_xml and '<w:tab' not in p_xml:
                return rebuild_single_style_para(p_xml, updated)
        return out_p

    return re.sub(r'<w:p\b[^>]*>.*?</w:p>', proc_p, xml_str, flags=re.DOTALL)


def resize_vertical_student_table(tbl_xml: str, students: list, has_sigma_count: int, base_target_w: int = None) -> str:
    """Resize any vertical-header student table (Inst 2/6 Formatif, Inst 7-10 Keagamaan, Inst Khas RA) to exact len(students)."""
    n_stu = max(1, len(students))
    grid_m = re.search(r'<w:tblGrid>(.*?)</w:tblGrid>', tbl_xml, re.DOTALL)
    if not grid_m:
        return tbl_xml
    old_cols = [int(x) for x in re.findall(r'<w:gridCol\b[^>]*w:w="(\d+)"', grid_m.group(1))]
    old_total = sum(old_cols)

    col0_w = old_cols[0]
    col1_w = old_cols[1]
    tail_ws = old_cols[-has_sigma_count:] if has_sigma_count > 0 else []
    old_stu_count = len(old_cols) - 2 - has_sigma_count
    if old_stu_count < 1:
        return tbl_xml

    # Choose balanced total width: if n_stu <= 15 use compact width (<=10868), if > 15 stretch up to 15138 (landscape full width)
    if base_target_w is not None:
        target_w = base_target_w if n_stu <= 16 else min(15138, max(base_target_w, col0_w + col1_w + sum(tail_ws) + n_stu * 440))
    else:
        target_w = old_total if n_stu <= 16 else 15138

    avail_for_stu = target_w - col0_w - col1_w - sum(tail_ws)
    stu_w = max(320, avail_for_stu // n_stu)
    # Keep col1_w adjusted by small remainder so sum == target_w
    used_w = col0_w + col1_w + sum(tail_ws) + stu_w * n_stu
    col1_w_adj = max(1200, col1_w + (target_w - used_w))
    new_grid = [col0_w, col1_w_adj] + [stu_w] * n_stu + tail_ws
    target_w = sum(new_grid)

    # Update tblW and ensure centered
    tbl_xml = re.sub(r'(<w:tblW\b[^>]*w:w=")\d+(")', lambda m: f'{m.group(1)}{target_w}{m.group(2)}', tbl_xml, count=1)
    if '<w:jc w:val="center"/>' not in tbl_xml.split('<w:tblGrid>')[0]:
        tbl_xml = re.sub(r'(<w:tblW\b[^>]*/?>)', r'\1<w:jc w:val="center"/>', tbl_xml, count=1)

    new_grid_xml = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in new_grid) + '</w:tblGrid>'
    tbl_xml = re.sub(r'<w:tblGrid>.*?</w:tblGrid>', new_grid_xml, tbl_xml, count=1, flags=re.DOTALL)

    tp, rows, ts = split_rows(tbl_xml)
    new_rows = []
    for ri, r in enumerate(rows):
        rp, tcs, rs = split_cells(r)
        if len(tcs) != len(old_cols):
            new_rows.append(r)
            continue
        out_cells = [set_tcw(tcs[0], col0_w), set_tcw(tcs[1], col1_w_adj)]
        sample_stu_cell = strip_para_id(tcs[2 + min(old_stu_count - 1, 0)])
        for s_idx in range(n_stu):
            base_cell = tcs[2 + s_idx] if s_idx < old_stu_count else sample_stu_cell
            c_xml = set_tcw(base_cell, stu_w)
            if ri == 0:
                nm = students[s_idx]
                c_xml = replace_only_p_in_cell(
                    c_xml,
                    lambda p, name=nm: rebuild_single_style_para(
                        p, name, fallback_rpr='<w:rPr><w:b/><w:bCs/><w:color w:val="FFFFFF"/></w:rPr>'
                    )
                )
            out_cells.append(c_xml)
        if has_sigma_count > 0:
            for ti_i, tw in enumerate(tail_ws):
                out_cells.append(set_tcw(tcs[-has_sigma_count + ti_i], tw))
        new_rows.append(rp + ''.join(out_cells) + rs)
    return tp + ''.join(new_rows) + ts


def plan_balanced_groups(students: list, total_weeks: int, group_size: int, seed: int) -> list:
    """Create balanced random subsets of size group_size across total_weeks."""
    rng = random.Random(seed)
    n = len(students)
    if n == 0:
        return [[] for _ in range(total_weeks)]
    k = min(group_size, n)
    total_slots = total_weeks * k
    base_q, rem = divmod(total_slots, n)
    order = students[:]
    rng.shuffle(order)
    remaining = {s: base_q + (1 if i < rem else 0) for i, s in enumerate(order)}

    plan = []
    for _ in range(total_weeks):
        cands = students[:]
        rng.shuffle(cands)
        cands.sort(key=lambda s: remaining[s], reverse=True)
        chosen = cands[:k]
        for s in chosen:
            remaining[s] -= 1
        rng.shuffle(chosen)
        # If fewer than group_size students exist in class, cycle cleanly
        while len(chosen) < group_size:
            chosen.append(students[len(chosen) % n])
        plan.append(chosen)
    return plan


def choose_checked_anekdot(fmt_names: list, marks_4x6: list, usage: dict, rng: random.Random) -> list:
    elig = [[fmt_names[c] for c in range(len(fmt_names)) if marks_4x6[tp][c]] for tp in range(4)]
    # Try distinct 4-tuple first
    best_score = None
    best = []
    for a0 in elig[0]:
        for a1 in elig[1]:
            if len(set(fmt_names)) >= 4 and a1 == a0:
                continue
            for a2 in elig[2]:
                if len(set(fmt_names)) >= 4 and a2 in (a0, a1):
                    continue
                for a3 in elig[3]:
                    if len(set(fmt_names)) >= 4 and a3 in (a0, a1, a2):
                        continue
                    key = (max(usage[a0], usage[a1], usage[a2], usage[a3]), usage[a0] + usage[a1] + usage[a2] + usage[a3])
                    if best_score is None or key < best_score:
                        best_score = key
                        best = [(a0, a1, a2, a3)]
                    elif key == best_score:
                        best.append((a0, a1, a2, a3))
    if not best:
        picked = [rng.choice(e) if e else fmt_names[i % len(fmt_names)] for i, e in enumerate(elig)]
    else:
        picked = list(rng.choice(best))
    for s in picked:
        usage[s] = usage.get(s, 0) + 1
    return picked


def extract_keagamaan_week_fields(src_bytes: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(src_bytes)) as dz:
        root = ET.fromstring(dz.read('word/document.xml'))
    paras = [''.join(t.text or '' for t in p.iter(W + 't')).strip() for p in root.iter(W + 'p')]
    paras = [p for p in paras if p]
    info = {}
    for i, t in enumerate(paras):
        if t in ('Tema', 'Sub Tema', 'Semester', 'Minggu Ke') and i + 1 < len(paras):
            info[t] = re.sub(r'^:\s*', '', paras[i + 1]).strip()
        elif t.startswith('Adab fokus pekan ini:'):
            info['AdabFokus'] = t.split('Adab fokus pekan ini:', 1)[1].strip()
        elif t.startswith('Doa fokus pekan ini:'):
            info['DoaFokus'] = t.split('Doa fokus pekan ini:', 1)[1].strip()
        elif t.startswith('Hadits fokus pekan ini:'):
            info['HaditsFokus'] = t.split('Hadits fokus pekan ini:', 1)[1].strip()
    return info


def build_keagamaan_docx(src_template_path: str, cfg: dict, week_num: int, is_sem2: bool) -> bytes:
    with open(src_template_path, 'rb') as sf:
        info = extract_keagamaan_week_fields(sf.read())

    # Apply any user week override from DB
    wo = cfg.get('week_overrides')
    ov = wo.get(str(week_num), {}) if isinstance(wo, dict) else {}
    tema = ov.get('tema') or info.get('Tema', '')
    sub_tema = ov.get('sub_tema') or info.get('Sub Tema', '')
    minggu_ke = shift_years(ov.get('minggu_ke') or info.get('Minggu Ke', ''), int(cfg['year_start']), int(cfg['year_end']))
    semester_lbl = info.get('Semester') or ('II (Dua) — Genap' if is_sem2 else 'I (Satu) — Ganjil')
    adab = ov.get('adab_fokus') or info.get('AdabFokus', '')
    doa = ov.get('doa_fokus') or info.get('DoaFokus', '-')
    hadits = ov.get('hadits_fokus') or info.get('HaditsFokus', '-')

    master_parts = {}
    master_order = []
    with zipfile.ZipFile(P12_MASTER, 'r') as mz:
        for ie in mz.infolist():
            master_order.append(ie.filename)
            master_parts[ie.filename] = mz.read(ie.filename)
    xml = master_parts['word/document.xml'].decode('utf-8')

    school = cfg['school_name']
    principal = cfg['principal_name']
    teacher = cfg['teacher_name']
    city = cfg['city']
    age_full = cfg['age_group']
    alokasi = cfg['alokasi_waktu']
    ystart = int(cfg['year_start'])
    yend = int(cfg['year_end'])
    year_peng = str(yend if is_sem2 else ystart)
    students = cfg['students']

    # Header & Identitas
    xml = replace_para_by_id(xml, '4CBEC68E', f'<w:p w14:paraId="4CBEC68E" w14:textId="2F2A005F" w:rsidR="00434CC4" w:rsidRDefault="006166AE"><w:pPr><w:spacing w:after="40" w:line="264" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t>{escape(school.upper())}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '01F6E131', f'<w:p w14:paraId="01F6E131" w14:textId="795D0C3B" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:after="160" w:line="264" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:i/><w:iCs/><w:color w:val="5A5A5A"/></w:rPr><w:t>Tahun Ajaran {ystart}/{yend}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '5A213FB7', f'<w:p w14:paraId="5A213FB7" w14:textId="0106B242" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>: {escape(teacher)}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '4B9E6302', f'<w:p w14:paraId="4B9E6302" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>: {escape(age_full)}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '51A0F96D', f'<w:p w14:paraId="51A0F96D" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>: {escape(tema)}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '2445074B', f'<w:p w14:paraId="2445074B" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>: {escape(sub_tema)}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '30AA528F', f'<w:p w14:paraId="30AA528F" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>: {escape(semester_lbl)}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '4B3C8A98', f'<w:p w14:paraId="4B3C8A98" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>: {escape(minggu_ke)}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '71DEAE4D', f'<w:p w14:paraId="71DEAE4D" w14:textId="4A6D0BD7" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>: {escape(alokasi)}</w:t></w:r></w:p>')

    # Adab fokus
    xml = replace_para_by_id(xml, '6AA82B99', f'<w:p w14:paraId="6AA82B99" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:after="60" w:line="264" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr><w:r><w:rPr><w:b/><w:bCs/><w:color w:val="C2185B"/></w:rPr><w:t xml:space="preserve">Adab fokus pekan ini: </w:t></w:r><w:r><w:t>{escape(adab)}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '1C39ECD5', f'<w:p w14:paraId="1C39ECD5" w14:textId="77777777" w:rsidR="006166AE" w:rsidRDefault="006166AE"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>★ {escape(adab)}</w:t></w:r></w:p>')

    # Doa fokus + sync ★
    xml = replace_para_by_id(xml, '1C75D845', f'<w:p w14:paraId="1C75D845" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:after="60" w:line="264" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr><w:r><w:rPr><w:b/><w:bCs/><w:color w:val="C2185B"/></w:rPr><w:t xml:space="preserve">Doa fokus pekan ini: </w:t></w:r><w:r><w:t>{escape(doa)}</w:t></w:r></w:p>')
    doa_parts = {p.strip().lower() for p in doa.split('·') if p.strip() and p.strip() != '-'}
    for num, name, teks_pid, ceklis_pid in P12_DOAS:
        is_f = name.lower() in doa_parts
        t_txt = f'{num}. {name}   ★ fokus pekan ini' if is_f else f'{num}. {name}'
        c_txt = f'{name}  ★' if is_f else name
        xml = replace_para_by_id(xml, teks_pid, f'<w:p w14:paraId="{teks_pid}" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:keepNext/><w:spacing w:before="140" w:after="30"/></w:pPr><w:r><w:rPr><w:b/><w:bCs/><w:color w:val="C2185B"/></w:rPr><w:t>{escape(t_txt)}</w:t></w:r></w:p>')
        xml = replace_para_by_id(xml, ceklis_pid, f'<w:p w14:paraId="{ceklis_pid}" w14:textId="77777777" w:rsidR="006166AE" w:rsidRDefault="006166AE"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr><w:r><w:t>{escape(c_txt)}</w:t></w:r></w:p>')

    # Hadits fokus + sync ★ + anti blank page
    xml = replace_para_by_id(xml, '5E9A2D9E', f'<w:p w14:paraId="5E9A2D9E" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:after="60" w:line="264" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr><w:r><w:rPr><w:b/><w:bCs/><w:color w:val="C2185B"/></w:rPr><w:t xml:space="preserve">Hadits fokus pekan ini: </w:t></w:r><w:r><w:t>{escape(hadits)}</w:t></w:r></w:p>')
    h2_f = 'tidak menyayangi' in hadits.lower()
    h2_t = '2. Siapa tidak menyayangi, tidak akan disayangi   ★ fokus pekan ini' if h2_f else '2. Siapa tidak menyayangi, tidak akan disayangi'
    xml = replace_para_by_id(xml, '1C65C3B8', f'<w:p w14:paraId="1C65C3B8" w14:textId="77777777" w:rsidR="006166AE" w:rsidRDefault="006166AE"><w:pPr><w:keepNext/><w:spacing w:before="140" w:after="30"/></w:pPr><w:r><w:rPr><w:b/><w:bCs/><w:color w:val="C2185B"/></w:rPr><w:t>{escape(h2_t)}</w:t></w:r></w:p>')
    h2_c = ('<w:r><w:t>Siapa tidak menyayangi, tidak akan disayangi  —  HR. Bukhari no. 5997; Muslim no. 2318</w:t></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r><w:r><w:rPr><w:rFonts w:ascii="Segoe UI Symbol" w:hAnsi="Segoe UI Symbol" w:cs="Segoe UI Symbol"/></w:rPr><w:t>★</w:t></w:r>') if h2_f else '<w:r><w:t>Siapa tidak menyayangi, tidak akan disayangi  —  HR. Bukhari no. 5997; Muslim no. 2318</w:t></w:r>'
    xml = replace_para_by_id(xml, '2208F689', f'<w:p w14:paraId="2208F689" w14:textId="70DF8D02" w:rsidR="006166AE" w:rsidRDefault="006166AE"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr>{h2_c}</w:p>')
    xml = replace_para_by_id(xml, '2EBA7C2B', '')
    xml = replace_para_by_id(xml, '433A549D', '<w:p w14:paraId="433A549D" w14:textId="77777777" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:pageBreakBefore/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:b/><w:bCs/><w:color w:val="FFFFFF"/></w:rPr><w:t>CEKLIS CAPAIAN HAFALAN HADITS</w:t></w:r></w:p>')

    # Pengesahan + cross-ref school names
    xml = xml.replace('Kepala KB Al Muawwanah', f'Kepala {escape(school)}')
    xml = xml.replace('Ita Wahyu Lestari, S.Pd.I.', escape(principal))
    xml = xml.replace('Lembar Verifikasi Teks Islami — KB Al Muawwanah', f'Lembar Verifikasi Teks Islami — {escape(school)}')
    xml = replace_para_by_id(xml, '50B32244', f'<w:p w14:paraId="50B32244" w14:textId="447087FF" w:rsidR="00434CC4" w:rsidRDefault="006166AE"><w:pPr><w:spacing w:after="80" w:line="264" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:r><w:t xml:space="preserve">{escape(city)},                           {year_peng}</w:t></w:r></w:p>')
    xml = replace_para_by_id(xml, '5A14EAA6', f'<w:p w14:paraId="5A14EAA6" w14:textId="24A46CDD" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:after="80" w:line="264" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:r><w:t xml:space="preserve">( {escape(teacher)} )</w:t></w:r></w:p>')

    # Referensi
    if cfg.get('curriculum_mode', 'aisyiyah') == 'ra':
        ref_pre = (
            f'SK BSKAP 046/H/KR/2025 tentang Capaian Pembelajaran Fase Fondasi | '
            f'KMA 1503/2025 tentang Kurikulum Berbasis Cinta pada RA | '
            f'SK Dirjen Pendis 6077/2025 tentang Kurikulum Operasional RA (Panca Cinta & Matriks Materi Pokok) | '
            f'SK Dirjen Pendis 9941/2025 tentang CP PAI dan Bahasa Arab Madrasah | '
            f'Panduan CP Fase Fondasi Edisi Revisi 2025 | '
            f'Panduan Pembelajaran dan Asesmen Edisi Revisi 2025 | '
            f'Permendikdasmen 1/2026 tentang Standar Proses | '
            f'Peta Tema & TP {school} TA {ystart}/{yend}'
        )
    else:
        ref_pre = (
            f'SK BSKAP 046/H/KR/2025 tentang Capaian Pembelajaran Fase Fondasi | '
            f'SK Dirjen Pendis 9941/2025 tentang CP PAI dan Bahasa Arab Madrasah | '
            f'Panduan CP Fase Fondasi Edisi Revisi 2025 | '
            f'Panduan Pembelajaran dan Asesmen Edisi Revisi 2025 | '
            f'Permendikdasmen 1/2026 tentang Standar Proses | '
            f'Buku Panduan Kurikulum PAUD Aisyiyah Divisi PAUD Aisyiyah 2024 | '
            f'Peta Tema & TP {school} TA {ystart}/{yend}'
        )
    ref_tail = f'(Tema: {tema}; Sub-Tema: {sub_tema}).'
    xml = replace_para_by_id(xml, '1FE7BDD5', f'<w:p w14:paraId="1FE7BDD5" w14:textId="60922B07" w:rsidR="00434CC4" w:rsidRDefault="00000000"><w:pPr><w:spacing w:line="264" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr><w:r><w:rPr><w:i/><w:iCs/></w:rPr><w:t xml:space="preserve">Referensi: {escape(ref_pre)} {escape(ref_tail)}</w:t></w:r></w:p>')

    # Resize all 4 student tables dynamically to len(students)
    def proc_tbl(m):
        t = m.group(0)
        if '<w:t>Kafa</w:t>' not in t:
            return t
        has_sig = 1 if 'Σ ☑' in t else 0
        return resize_vertical_student_table(t, students, has_sigma_count=has_sig, base_target_w=10868)

    xml = re.sub(r'<w:tbl>.*?</w:tbl>', proc_tbl, xml, flags=re.DOTALL)
    ET.fromstring(xml.encode('utf-8'))

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as oz:
        for name in master_order:
            oz.writestr(name, xml.encode('utf-8') if name == 'word/document.xml' else master_parts[name])
    return buf.getvalue()


def transform_rpm_xml(xml_str: str, cfg: dict, week_num: int, sem_num: int) -> str:
    students = cfg['students']
    n_stu = max(1, len(students))
    week_idx = (week_num - 1) if sem_num == 1 else (week_num - 19)
    week_idx = max(0, week_idx)
    main_student = students[week_idx % n_stu]
    child_age = cfg.get('child_age_label', '3 tahun')

    # Apply global school/teacher/principal/city/age/year replacements first
    xml_str = apply_global_text_replacements(xml_str, cfg)

    prefix, children, suffix = split_top_level_elements(xml_str)

    # Detect whether this RPM has enriched Formatif/Anekdot/Ceklis (Sem 1 BU_NUR) or blank (Sem 2)
    old_main = None
    marks_4x6 = None
    for ch in children:
        if ch.startswith('<w:p'):
            txt = unescape_xml(get_para_text(ch)).strip()
            m = re.match(r'^Nama Anak:\s*([A-Za-z]+)\s*\(', txt)
            if m and old_main is None:
                old_main = m.group(1)
        elif ch.startswith('<w:tbl'):
            txt = unescape_xml(get_para_text(ch))
            if 'Capaian Tiap Anak' in txt:
                _, rows, _ = split_rows(ch)
                if len(rows) >= 6:
                    _, r1_tcs, _ = split_cells(rows[1])
                    if len(r1_tcs) >= 8:
                        marks_4x6 = []
                        for r in rows[2:6]:
                            _, tcs, _ = split_cells(r)
                            marks_4x6.append(['☑' in unescape_xml(get_para_text(c)) for c in tcs[2:8]])

    # Deterministic balanced plans seeded by class_id + semester
    base_seed = 20260720 + int(cfg.get('class_id', 1)) * 97 + sem_num * 31
    total_weeks = 18 if sem_num == 1 else 16
    fmt_plan = plan_balanced_groups(students, total_weeks, 6, seed=base_seed)
    fmt_names = fmt_plan[week_idx % total_weeks]

    # Pick 4 checked Anekdot names cleanly
    anek_names = None
    if marks_4x6 is not None:
        usage = {s: 0 for s in students}
        rng = random.Random(base_seed + 1000)
        for wi in range(week_idx + 1):
            anek_names = choose_checked_anekdot(fmt_plan[wi % total_weeks], marks_4x6, usage, rng)

    wo = cfg.get('week_overrides')
    ov = wo.get(str(week_num), {}) if isinstance(wo, dict) else {}

    new_children = []
    for ch in children:
        if ch.startswith('<w:p'):
            txt = unescape_xml(get_para_text(ch)).strip()
            if txt.startswith('Nama Anak:'):
                open_m = re.match(r'<w:p\b[^>]*>', ch)
                ppr_m = re.search(r'<w:pPr>.*?</w:pPr>', ch, re.DOTALL)
                ppr = ppr_m.group(0) if ppr_m else ''
                ch = (
                    f'{open_m.group(0)}{ppr}'
                    f'<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space="preserve">Nama Anak: </w:t></w:r>'
                    f'<w:r><w:t>{escape(main_student)} ({escape(child_age)})</w:t></w:r></w:p>'
                )
            new_children.append(ch)
            continue

        if not ch.startswith('<w:tbl'):
            new_children.append(ch)
            continue

        tbl_txt = unescape_xml(get_para_text(ch))

        # Apply week overrides on Identitas table if provided
        if 'Nama Guru' in tbl_txt and 'Jenjang Usia' in tbl_txt and ov:
            tp, rows, ts = split_rows(ch)
            for ri in range(len(rows)):
                rp, tcs, rs = split_cells(rows[ri])
                lbl = unescape_xml(get_para_text(tcs[0])).strip()
                if lbl == 'Tema' and ov.get('tema'):
                    tcs[1] = replace_only_p_in_cell(tcs[1], lambda p: rebuild_single_style_para(p, f':  {ov["tema"]}'))
                elif lbl == 'Sub Tema' and ov.get('sub_tema'):
                    tcs[1] = replace_only_p_in_cell(tcs[1], lambda p: rebuild_single_style_para(p, f':  {ov["sub_tema"]}'))
                elif lbl == 'Minggu Ke' and ov.get('minggu_ke'):
                    tcs[1] = replace_only_p_in_cell(tcs[1], lambda p: rebuild_single_style_para(p, f':  {ov["minggu_ke"]}'))
                rows[ri] = rp + ''.join(tcs) + rs
            ch = tp + ''.join(rows) + ts

        # Ceklis narrative
        elif 'Hasil Pengamatan (Narasi)' in tbl_txt and old_main:
            tp, rows, ts = split_rows(ch)
            for ri in range(1, len(rows)):
                rp, tcs, rs = split_cells(rows[ri])
                if len(tcs) >= 4:
                    old_nar = unescape_xml(get_para_text(tcs[3]))
                    if old_nar.strip():
                        new_nar = replace_word_exact(old_nar, old_main, main_student)
                        tcs[3] = replace_only_p_in_cell(tcs[3], lambda p, t=new_nar: rebuild_single_style_para(p, t))
                rows[ri] = rp + ''.join(tcs) + rs
            ch = tp + ''.join(rows) + ts

        # Formatif 6-student table
        elif 'Capaian Tiap Anak' in tbl_txt and marks_4x6 is not None:
            new_grid = [530, 1830, 930, 930, 930, 930, 930, 930, 1080, 1080]
            new_grid_xml = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in new_grid) + '</w:tblGrid>'
            ch = re.sub(r'<w:tblGrid>.*?</w:tblGrid>', new_grid_xml, ch, count=1, flags=re.DOTALL)

            def set_lr_mar(tc_xml: str, mar: int) -> str:
                tc_xml = re.sub(r'(<w:left\b[^>]*w:w=")\d+(")', lambda m: f'{m.group(1)}{mar}{m.group(2)}', tc_xml, count=1)
                tc_xml = re.sub(r'(<w:right\b[^>]*w:w=")\d+(")', lambda m: f'{m.group(1)}{mar}{m.group(2)}', tc_xml, count=1)
                return tc_xml

            def build_fmt_hdr_para(p_xml: str, nm: str) -> str:
                open_m = re.match(r'<w:p\b[^>]*>', p_xml)
                ppr_m = re.search(r'<w:pPr>.*?</w:pPr>', p_xml, re.DOTALL)
                ppr = ppr_m.group(0) if ppr_m else ''
                return (
                    f'{open_m.group(0)}{ppr}'
                    f'<w:r><w:rPr><w:b/><w:bCs/><w:color w:val="FFFFFF"/>'
                    f'<w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr>'
                    f'<w:t>{escape(nm)}</w:t></w:r></w:p>'
                )

            tp, rows, ts = split_rows(ch)
            r0p, r0_tcs, r0s = split_cells(rows[0])
            for i, w in enumerate([530, 1830, 5580, 1080, 1080]):
                r0_tcs[i] = set_tcw(r0_tcs[i], w)
                if i in (3, 4):
                    r0_tcs[i] = set_lr_mar(r0_tcs[i], 40)
            rows[0] = r0p + ''.join(r0_tcs) + r0s

            rp, tcs, rs = split_cells(rows[1])
            for c_idx, new_nm in enumerate(fmt_names):
                tcs[2 + c_idx] = set_tcw(tcs[2 + c_idx], 930)
                tcs[2 + c_idx] = set_lr_mar(tcs[2 + c_idx], 20)
                tcs[2 + c_idx] = replace_only_p_in_cell(tcs[2 + c_idx], lambda p, nm=new_nm: build_fmt_hdr_para(p, nm))
            rows[1] = rp + ''.join(tcs) + rs

            for ri in range(2, len(rows)):
                r_p, r_tcs, r_s = split_cells(rows[ri])
                for i, w in enumerate(new_grid):
                    if i < len(r_tcs):
                        r_tcs[i] = set_tcw(r_tcs[i], w)
                rows[ri] = r_p + ''.join(r_tcs) + r_s
            ch = tp + ''.join(rows) + ts

        # Catatan Anekdot
        elif 'Peristiwa / Perilaku Teramati' in tbl_txt and anek_names is not None:
            tp, rows, ts = split_rows(ch)
            for tp_idx in range(min(4, len(rows) - 1)):
                rp, tcs, rs = split_cells(rows[1 + tp_idx])
                chosen_nm = anek_names[tp_idx]
                old_c1 = unescape_xml(get_para_text(tcs[1])).strip()
                m1 = re.match(r'^(.*?—)\s*([A-Za-z]+)\s*$', old_c1)
                if m1:
                    old_nm = m1.group(2)
                    new_c1 = f'{m1.group(1)} {chosen_nm}'
                    tcs[1] = replace_only_p_in_cell(tcs[1], lambda p, t=new_c1: rebuild_single_style_para(p, t))
                    old_c2 = unescape_xml(get_para_text(tcs[2]))
                    new_c2 = replace_word_exact(old_c2, old_nm, chosen_nm)
                    if new_c2 == old_c2:
                        for fb in ('Faiz', 'Aisyah'):
                            if re.search(r'\b' + fb + r'\b', old_c2):
                                new_c2 = replace_word_exact(old_c2, fb, chosen_nm)
                                break
                    tcs[2] = replace_only_p_in_cell(tcs[2], lambda p, t=new_c2: rebuild_single_style_para(p, t))
                rows[1 + tp_idx] = rp + ''.join(tcs) + rs
            ch = tp + ''.join(rows) + ts

        # Hasil Karya
        elif 'Hasil Analisis Karya' in tbl_txt and old_main:
            tp, rows, ts = split_rows(ch)
            for ri in range(1, len(rows)):
                rp, tcs, rs = split_cells(rows[ri])
                old_c1 = unescape_xml(get_para_text(tcs[1])).strip()
                m1 = re.match(r'^(.*?—)\s*([A-Za-z]+)\s*$', old_c1)
                if m1:
                    new_c1 = f'{m1.group(1)} {main_student}'
                    tcs[1] = replace_only_p_in_cell(tcs[1], lambda p, t=new_c1: rebuild_single_style_para(p, t))
                    old_c2 = unescape_xml(get_para_text(tcs[2]))
                    new_c2 = replace_word_exact(old_c2, old_main, main_student)
                    tcs[2] = replace_only_p_in_cell(tcs[2], lambda p, t=new_c2: rebuild_single_style_para(p, t))
                rows[ri] = rp + ''.join(tcs) + rs
            ch = tp + ''.join(rows) + ts

        new_children.append(ch)

    return prefix + ''.join(new_children) + suffix


def transform_formatif_xml(xml_str: str, cfg: dict, week_num: int, sem_num: int) -> str:
    students = cfg['students']
    n_stu = max(1, len(students))
    week_idx = (week_num - 1) if sem_num == 1 else (week_num - 19)
    week_idx = max(0, week_idx)
    main_student = students[week_idx % n_stu]

    total_weeks = 18 if sem_num == 1 else 16
    base_seed = 20260901 + int(cfg.get('class_id', 1)) * 97 + sem_num * 31
    anek_plan = plan_balanced_groups(students, total_weeks, 4, seed=base_seed)
    anek_names = anek_plan[week_idx % total_weeks]

    xml_str = apply_global_text_replacements(xml_str, cfg)
    prefix, children, suffix = split_top_level_elements(xml_str)
    ystart, yend = int(cfg['year_start']), int(cfg['year_end'])

    new_children = []
    for ch in children:
        if ch.startswith('<w:p'):
            pt = unescape_xml(get_para_text(ch))
            if 'Gandakan halaman ini bila jumlah murid melebihi 25 anak.' in pt:
                ch = rebuild_single_style_para(ch, pt.replace(' Gandakan halaman ini bila jumlah murid melebihi 25 anak.', ''))
            new_children.append(ch)
            continue

        if not ch.startswith('<w:tbl'):
            new_children.append(ch)
            continue

        tbl_txt = unescape_xml(get_para_text(ch))

        # Inst 2 (Rekap Ceklis Formatif Tiap Anak)
        if 'Σ ☑' in tbl_txt and ('Kafa' in tbl_txt or 'Nama Anak' in tbl_txt):
            ch = resize_vertical_student_table(ch, students, has_sigma_count=2, base_target_w=10498)

        # Inst 6 (Rekap Penilaian Rubrik)
        elif 'KKTP' in tbl_txt and ('Kafa' in tbl_txt or 'Nama Anak' in tbl_txt) and 'Σ ☑' not in tbl_txt:
            ch = resize_vertical_student_table(ch, students, has_sigma_count=0, base_target_w=9938)

        # Inst 3 (Catatan Anekdot)
        elif 'Peristiwa / Perilaku Teramati' in tbl_txt:
            tp, rows, ts = split_rows(ch)
            tp_idx = 0
            for ri in range(1, len(rows)):
                rp, tcs, rs = split_cells(rows[ri])
                if not unescape_xml(get_para_text(tcs[0])).strip():
                    continue
                if tp_idx >= 4:
                    break
                chosen_nm = anek_names[tp_idx]
                old_c1 = unescape_xml(get_para_text(tcs[1])).strip()
                old_c2 = unescape_xml(get_para_text(tcs[2])).strip()
                if not old_c1 and not old_c2 and week_num == 5 and sem_num == 1:
                    new_c1 = shift_years(P05_ANEKDOT_TEMPLATE[tp_idx][0].format(nm=chosen_nm), ystart, yend)
                    new_c2 = P05_ANEKDOT_TEMPLATE[tp_idx][1].format(nm=chosen_nm)
                    tcs[1] = replace_only_p_in_cell(tcs[1], lambda p, t=new_c1: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                    tcs[2] = replace_only_p_in_cell(tcs[2], lambda p, t=new_c2: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                elif old_c1:
                    m1 = re.match(r'^(.*?—)\s*([A-Za-z]+)\s*$', old_c1)
                    if m1:
                        old_nm = m1.group(2)
                        new_c1 = f'{m1.group(1)} {chosen_nm}'
                        new_c2 = replace_word_exact(old_c2, old_nm, chosen_nm)
                        if new_c2 == old_c2:
                            for fb in ('Faiz', 'Aisyah'):
                                if re.search(r'\b' + fb + r'\b', old_c2):
                                    new_c2 = replace_word_exact(old_c2, fb, chosen_nm)
                                    break
                        tcs[1] = replace_only_p_in_cell(tcs[1], lambda p, t=new_c1: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                        tcs[2] = replace_only_p_in_cell(tcs[2], lambda p, t=new_c2: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                rows[ri] = rp + ''.join(tcs) + rs
                tp_idx += 1
            ch = tp + ''.join(rows) + ts

        # Inst 4 (Hasil Karya)
        elif 'Hasil Analisis Karya' in tbl_txt:
            tp, rows, ts = split_rows(ch)
            for ri in range(1, len(rows)):
                rp, tcs, rs = split_cells(rows[ri])
                old_c1 = unescape_xml(get_para_text(tcs[1])).strip()
                old_c2 = unescape_xml(get_para_text(tcs[2])).strip()
                if not old_c1 and not old_c2 and week_num == 5 and sem_num == 1 and ri - 1 < 4:
                    new_c1 = shift_years(P05_HK_TEMPLATE[ri - 1][0].format(nm=main_student), ystart, yend)
                    new_c2 = P05_HK_TEMPLATE[ri - 1][1].format(nm=main_student)
                    tcs[1] = replace_only_p_in_cell(tcs[1], lambda p, t=new_c1: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                    tcs[2] = replace_only_p_in_cell(tcs[2], lambda p, t=new_c2: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                elif old_c1:
                    m1 = re.match(r'^(.*?—)\s*([A-Za-z]+)\s*$', old_c1)
                    if m1:
                        old_nm = m1.group(2)
                        new_c1 = f'{m1.group(1)} {main_student}'
                        new_c2 = replace_word_exact(old_c2, old_nm, main_student)
                        tcs[1] = replace_only_p_in_cell(tcs[1], lambda p, t=new_c1: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                        tcs[2] = replace_only_p_in_cell(tcs[2], lambda p, t=new_c2: rebuild_single_style_para(p, t, '<w:rPr><w:i/><w:iCs/></w:rPr>'))
                rows[ri] = rp + ''.join(tcs) + rs
            ch = tp + ''.join(rows) + ts

        new_children.append(ch)
    return prefix + ''.join(new_children) + suffix


def transform_khas_ra_xml(xml_str: str, cfg: dict) -> str:
    students = cfg['students']
    xml_str = apply_global_text_replacements(xml_str, cfg)

    def proc_tbl(m):
        t = m.group(0)
        if t.count('Nama Anak') >= 5:
            has_sig = 1 if 'Σ' in t else 0
            return resize_vertical_student_table(t, students, has_sigma_count=has_sig, base_target_w=10868)
        return t

    return re.sub(r'<w:tbl>.*?</w:tbl>', proc_tbl, xml_str, flags=re.DOTALL)


def transform_rekap_sumatif_xml(xml_str: str, cfg: dict) -> str:
    students = cfg['students']
    n_stu = max(1, len(students))
    xml_str = apply_global_text_replacements(xml_str, cfg)

    def proc_tbl(m):
        t = m.group(0)
        if 'Adira' not in t or 'Bima' not in t:
            return t
        grid_m = re.search(r'<w:tblGrid>(.*?)</w:tblGrid>', t, re.DOTALL)
        if not grid_m:
            return t
        old_cols = [int(x) for x in re.findall(r'<w:gridCol\b[^>]*w:w="(\d+)"', grid_m.group(1))]
        old_total = sum(old_cols)  # ~13940
        col0_w = old_cols[0]
        col1_w = old_cols[1]
        old_stu_n = len(old_cols) - 2
        avail = old_total - col0_w - col1_w
        stu_w = max(320, avail // n_stu)
        col1_adj = col1_w + (old_total - (col0_w + col1_w + stu_w * n_stu))
        new_grid = [col0_w, col1_adj] + [stu_w] * n_stu

        new_grid_xml = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in new_grid) + '</w:tblGrid>'
        t = t[:grid_m.start()] + new_grid_xml + t[grid_m.end():]

        tp, rows, ts = split_rows(t)
        new_rows = []
        for ri, r in enumerate(rows):
            rp, tcs, rs = split_cells(r)
            if ri == 0 and len(tcs) == 3:
                # Update col1 width and col2 gridSpan + tcW
                c0 = set_tcw(tcs[0], col0_w)
                c1 = set_tcw(tcs[1], col1_adj)
                c2 = set_tcw(tcs[2], stu_w * n_stu)
                c2 = re.sub(r'(<w:gridSpan\b[^>]*w:val=")\d+(")', lambda gm: f'{gm.group(1)}{n_stu}{gm.group(2)}', c2, count=1)
                new_rows.append(rp + c0 + c1 + c2 + rs)
            elif len(tcs) == 2 + old_stu_n:
                out_c = [set_tcw(tcs[0], col0_w), set_tcw(tcs[1], col1_adj)]
                sample_c = strip_para_id(tcs[2])
                for si in range(n_stu):
                    base_c = tcs[2 + si] if si < old_stu_n else sample_c
                    c_xml = set_tcw(base_c, stu_w)
                    if ri == 1:
                        nm = students[si]
                        c_xml = replace_only_p_in_cell(c_xml, lambda p, name=nm: rebuild_single_style_para(p, name))
                    out_c.append(c_xml)
                new_rows.append(rp + ''.join(out_c) + rs)
            else:
                new_rows.append(r)
        return tp + ''.join(new_rows) + ts

    return re.sub(r'<w:tbl>.*?</w:tbl>', proc_tbl, xml_str, flags=re.DOTALL)


def transform_daftar_hadir_xml(xml_str: str, cfg: dict) -> str:
    students = cfg['students']
    xml_str = apply_global_text_replacements(xml_str, cfg)

    def proc_tbl(m):
        t = m.group(0)
        if 'Nama Murid' not in t:
            return t
        tp, rows, ts = split_rows(t)
        if len(rows) < 4:
            return t
        # rows[0] & rows[1] are headers, rows[2:] are numbered student rows (1..25)
        header_rows = rows[:2]
        data_rows = rows[2:]
        n_stu = max(1, len(students))
        # Expand data_rows if class has > 25 students
        sample_row = strip_para_id(data_rows[-1])
        while len(data_rows) < n_stu:
            data_rows.append(sample_row)
        # Keep exact n_stu rows (clean, no empty trailing rows)
        out_rows = header_rows[:]
        for idx in range(n_stu):
            rp, tcs, rs = split_cells(data_rows[idx])
            if len(tcs) >= 2:
                tcs[0] = replace_only_p_in_cell(tcs[0], lambda p, n=str(idx + 1): rebuild_single_style_para(p, n))
                tcs[1] = replace_only_p_in_cell(tcs[1], lambda p, nm=students[idx]: rebuild_single_style_para(p, nm))
            out_rows.append(rp + ''.join(tcs) + rs)
        return tp + ''.join(out_rows) + ts

    return re.sub(r'<w:tbl>.*?</w:tbl>', proc_tbl, xml_str, flags=re.DOTALL)


def generate_single_file(module_code: str, sem_num: int, template_file: str, week_num, cfg: dict, out_path: str):
    tpl_path = os.path.join(TPL_ROOT, f'sem{sem_num}', module_code, template_file)
    if not os.path.isfile(tpl_path):
        raise FileNotFoundError(f'Template not found: {tpl_path}')

    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    # Special master-based builder for 06-ASESMEN-KEAGAMAAN
    if module_code == '06-ASESMEN-KEAGAMAAN':
        docx_bytes = build_keagamaan_docx(tpl_path, cfg, week_num or 1, is_sem2=(sem_num == 2))
        with open(out_path, 'wb') as f:
            f.write(docx_bytes)
        return

    parts = {}
    order = []
    with zipfile.ZipFile(tpl_path, 'r') as z:
        for ie in z.infolist():
            order.append(ie.filename)
            parts[ie.filename] = z.read(ie.filename)

    xml_str = parts['word/document.xml'].decode('utf-8')

    if module_code == '03-RPM':
        new_xml = transform_rpm_xml(xml_str, cfg, week_num or 1, sem_num)
    elif module_code == '05-ASESMEN-FORMATIF':
        new_xml = transform_formatif_xml(xml_str, cfg, week_num or 1, sem_num)
    elif module_code == '07-ASESMEN-KHAS-RA':
        new_xml = transform_khas_ra_xml(xml_str, cfg)
    elif module_code == '08-REKAP-SUMATIF':
        new_xml = transform_rekap_sumatif_xml(xml_str, cfg)
    elif module_code == '10-DAFTAR-HADIR':
        new_xml = transform_daftar_hadir_xml(xml_str, cfg)
    else:
        new_xml = apply_global_text_replacements(xml_str, cfg)

    # Validate XML before writing
    ET.fromstring(new_xml.encode('utf-8'))

    with zipfile.ZipFile(out_path, 'w', compression=zipfile.ZIP_DEFLATED) as oz:
        for name in order:
            oz.writestr(name, new_xml.encode('utf-8') if name == 'word/document.xml' else parts[name])


def main():
    if len(sys.argv) < 2:
        print('Usage: generate_doc.py <job.json>', file=sys.stderr)
        sys.exit(2)
    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        job = json.load(f)

    cfg = job['config']
    tasks = job['tasks']
    generated = []
    for t in tasks:
        generate_single_file(
            module_code=t['module'],
            sem_num=int(t['semester']),
            template_file=t['template_file'],
            week_num=t.get('week_num'),
            cfg=cfg,
            out_path=t['out_path'],
        )
        generated.append(t['out_path'])
    print(json.dumps({'ok': True, 'count': len(generated)}))


if __name__ == '__main__':
    main()
