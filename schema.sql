DROP TABLE IF EXISTS students;

CREATE TABLE students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    no TEXT,
    nama TEXT NOT NULL,
    no_pendaftaran TEXT NOT NULL,
    tgl_daftar TEXT,
    jenis_kelamin TEXT,
    gel TEXT,
    jurusan_1 TEXT,
    jurusan_2 TEXT,
    jurusan_3 TEXT,
    asal_kec TEXT,
    asal_kab TEXT,
    asal_prov TEXT,
    asal_sekolah TEXT NOT NULL,
    tahun_lulus_sekolah TEXT,
    jurusan_sekolah TEXT,
    jalur_daftar TEXT,
    kelas_kuliah TEXT,
    nama_ortu TEXT,
    kontak_ortu TEXT,
    info_dari TEXT,
    direkomendasikan_oleh TEXT,
    kontak TEXT,
    hubungan TEXT,
    mengundurkan_diri TEXT,
    alasan_mengundurkan_diri TEXT,
    pindah_dari_prodi TEXT,
    upload_berkas TEXT,
    status TEXT NOT NULL,
    tahun INTEGER NOT NULL
);

DROP TABLE IF EXISTS laporan;

CREATE TABLE laporan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    filepath TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

DROP TABLE IF EXISTS student_files;

CREATE TABLE student_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    filepath TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Prediction System Tables
DROP TABLE IF EXISTS prediction_results;
CREATE TABLE prediction_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_id TEXT UNIQUE NOT NULL,
    prediction_type TEXT NOT NULL,
    year_range_start INTEGER NOT NULL,
    year_range_end INTEGER NOT NULL,
    parameters TEXT NOT NULL, -- JSON string of parameters
    results TEXT NOT NULL, -- JSON string of prediction results
    confidence_score REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'completed'
);

DROP TABLE IF EXISTS prediction_metadata;
CREATE TABLE prediction_metadata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_id TEXT NOT NULL,
    model_type TEXT NOT NULL,
    feature_importance TEXT, -- JSON string
    accuracy_metrics TEXT, -- JSON string
    processing_time REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (analysis_id) REFERENCES prediction_results(analysis_id)
);

DROP TABLE IF EXISTS prediction_history;
CREATE TABLE prediction_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_session TEXT,
    analysis_id TEXT NOT NULL,
    prediction_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (analysis_id) REFERENCES prediction_results(analysis_id)
);
