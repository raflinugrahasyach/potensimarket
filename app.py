from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, send_from_directory
from datetime import datetime
import pandas as pd
import sqlite3
import os
import sys
import json
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the updated validation
from validate_and_fix_excel_updated import validate_excel_headers_correct as validate_excel_headers

# Import comprehensive model prediction
from models.comprehensive_prediction_model import run_comprehensive_prediction_analysis

# Fungsi helper untuk run_prediction_analysis yang dipanggil di route
def run_prediction_analysis(target_year):
    """
    Wrapper function untuk menjalankan analisis prediksi komprehensif
    """
    return run_comprehensive_prediction_analysis(target_year)

app = Flask(__name__, template_folder='app/templates', static_folder='app/static')
app.secret_key = 'your_very_secret_key'
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    with app.open_resource('schema.sql', mode='r') as f:
        conn.cursor().executescript(f.read())
    conn.commit()
    conn.close()

users = {
    "admin": "password123"
}

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if username in users and users[username] == password:
            return jsonify({
                "success": True, 
                "message": "Login successful!",
                "redirect": url_for('dashboard')
            })
        else:
            return jsonify({
                "success": False, 
                "message": "Invalid username or password."
            })
            
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    try:
        total_students = conn.execute('SELECT COUNT(id) FROM students').fetchone()[0]
    except (sqlite3.OperationalError, TypeError):
        total_students = 0

    try:
        top_region_query = conn.execute('SELECT asal_prov, COUNT(asal_prov) as count FROM students GROUP BY asal_prov ORDER BY count DESC LIMIT 1').fetchone()
        top_region = top_region_query['asal_prov'] if top_region_query else 'N/A'
    except (sqlite3.OperationalError, TypeError):
        top_region = 'N/A'

    try:
        student_files = conn.execute('SELECT * FROM student_files ORDER BY created_at DESC').fetchall()
    except sqlite3.OperationalError:
        student_files = []
        
    conn.close()
    return render_template('dashboard.html', 
                           total_students=total_students, 
                           top_region=top_region, 
                           student_files=student_files)

@app.route('/prediksi_potensi')
def prediksi_potensi():
    return render_template('prediksi_potensi.html')

@app.route('/data_calon_mahasiswa', methods=['GET', 'POST'])
def data_calon_mahasiswa():
    conn = get_db_connection()
    students = conn.execute('SELECT * FROM students').fetchall()
    conn.close()
    return render_template('data_calon_mahasiswa.html', students=students)

@app.route('/unggah_data', methods=['POST'])
def unggah_data():
    if 'file' not in request.files:
        flash('No file part')
        return redirect(request.url)
    
    file = request.files['file']
    year = request.form.get('year')

    if file.filename == '':
        flash('No selected file')
        return redirect(request.url)

    if not year:
        flash('Tahun harus dipilih.')
        return redirect(request.url)
    
    # Validate year - allow current year and up to 100 years back
    current_year = datetime.now().year
    min_allowed_year = current_year - 100
    try:
        year_int = int(year)
        if year_int > current_year:
            flash(f'Tahun {year} tidak diperbolehkan. Hanya dapat mengunggah data untuk tahun {current_year} dan sebelumnya.')
            return redirect(request.url)
        elif year_int < min_allowed_year:
            flash(f'Tahun {year} terlalu jauh ke belakang. Sistem mendukung data hingga {min_allowed_year} (100 tahun ke belakang).')
            return redirect(request.url)
    except ValueError:
        flash('Format tahun tidak valid.')
        return redirect(request.url)

    conn = get_db_connection()
    existing_file = conn.execute('SELECT * FROM student_files WHERE filename LIKE ?', (f'{year}.%',)).fetchone()
    if existing_file:
        flash(f'Data untuk tahun {year} sudah ada. Harap hapus data yang ada sebelum mengunggah yang baru.')
        conn.close()
        return redirect(url_for('data_calon_mahasiswa'))

    if file:
        _, extension = os.path.splitext(file.filename)
        filename = f"{year}{extension}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        file.save(filepath)

        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(filepath, header=None)
            elif filename.endswith(('.xls', '.xlsx')):
                df = pd.read_excel(filepath, header=None)
            else:
                flash('Unsupported file type')
                conn.close()
                return redirect(url_for('data_calon_mahasiswa'))

            # Use the updated validation
            is_valid, message, expected_headers, actual_headers = validate_excel_headers(filepath)
            
            if not is_valid:
                flash(f"Validasi header gagal: {message}")
                conn.close()
                os.remove(filepath)
                return redirect(url_for('data_calon_mahasiswa'))

            # Read file with validated headers
            if filename.endswith('.csv'):
                df = pd.read_csv(filepath)
            elif filename.endswith(('.xls', '.xlsx')):
                df = pd.read_excel(filepath)
            
            # Clean data: remove empty rows
            df.dropna(how='all', inplace=True)
            df.reset_index(drop=True, inplace=True)

            if df.empty:
                flash("File yang diunggah kosong atau tidak memiliki data yang valid.")
                conn.close()
                os.remove(filepath)
                return redirect(url_for('data_calon_mahasiswa'))

            # Updated column mapping to match new template structure
            column_mapping = {
                'NO': 'no',
                'NAMA': 'nama',
                'NO. PENDAFTARAN': 'no_pendaftaran',
                'TGL. DAFTAR': 'tgl_daftar',
                'JENIS KELAMIN': 'jenis_kelamin',
                'GEL.': 'gel',
                'JURUSAN 1': 'jurusan_1',
                'JURUSAN 2': 'jurusan_2',
                'JURUSAN 3': 'jurusan_3',
                'ASAL KEC.': 'asal_kec',
                'ASAL KAB.': 'asal_kab',
                'ASAL PROV.': 'asal_prov',
                'ASAL SEKOLAH': 'asal_sekolah',
                'TAHUN LULUS SEKOLAH': 'tahun_lulus_sekolah',
                'JURUSAN SEKOLAH': 'jurusan_sekolah',
                'JALUR DAFTAR': 'jalur_daftar',
                'KELAS KULIAH': 'kelas_kuliah',
                'NAMA ORTU': 'nama_ortu',
                'KONTAK ORTU': 'kontak_ortu',
                'MENDAPATKAN INFORMASI DARI': 'info_dari',
                'NAMA REKOM': 'direkomendasikan_oleh',
                'KONTAK REKOM': 'kontak',
                'HUBUNGAN REKOM': 'hubungan',
                'MENGUNDURKAN DIRI': 'mengundurkan_diri',
                'ALASAN MENGUNDURKAN DIRI': 'alasan_mengundurkan_diri',
                'PINDAH DARI PRODI': 'pindah_dari_prodi',
                'UPLOAD BERKAS': 'upload_berkas',
                'LULUS': 'status',
                'DAFTAR ULANG': 'status',
                'TAHUN': 'tahun'
            }
            
            # Create new DataFrame with proper database columns
            new_df = pd.DataFrame()
            
            # Map data to database columns
            for excel_col, db_col in column_mapping.items():
                if excel_col in df.columns:
                    if excel_col == 'LULUS':
                        new_df[db_col] = df[excel_col].apply(lambda x: 'LULUS' if str(x).upper() == 'LULUS' else 'DAFTAR ULANG')
                    elif excel_col == 'DAFTAR ULANG':
                        new_df[db_col] = df[excel_col].apply(lambda x: 'DAFTAR ULANG' if str(x).upper() == 'SUDAH' else 'LULUS')
                    else:
                        new_df[db_col] = df[excel_col]
                else:
                    new_df[db_col] = None
            
            # Handle the status mapping properly
            if 'LULUS' in df.columns and 'DAFTAR ULANG' in df.columns:
                new_df['status'] = df['LULUS'].apply(lambda x: 'LULUS' if str(x).upper() == 'LULUS' else 'DAFTAR ULANG')
            elif 'LULUS' in df.columns:
                new_df['status'] = df['LULUS'].apply(lambda x: 'LULUS' if str(x).upper() == 'LULUS' else 'DAFTAR ULANG')
            elif 'DAFTAR ULANG' in df.columns:
                new_df['status'] = df['DAFTAR ULANG'].apply(lambda x: 'DAFTAR ULANG' if str(x).upper() == 'SUDAH' else 'LULUS')
            
            df = new_df
            
            # Validate mandatory columns
            if df['nama'].isnull().any() or df['no_pendaftaran'].isnull().any():
                flash("Kolom NAMA dan NO. PENDAFTARAN tidak boleh kosong.")
                conn.close()
                os.remove(filepath)
                return redirect(url_for('data_calon_mahasiswa'))

            # Handle NULL values for NOT NULL columns
            # Replace NULL/empty values with default values for NOT NULL columns
            if df['asal_sekolah'].isnull().any():
                df['asal_sekolah'] = df['asal_sekolah'].fillna('TIDAK DIKETAHUI')
            
            # Ensure no empty strings for NOT NULL columns
            df['asal_sekolah'] = df['asal_sekolah'].replace('', 'TIDAK DIKETAHUI')
            df['nama'] = df['nama'].replace('', 'TIDAK DIKETAHUI')
            df['no_pendaftaran'] = df['no_pendaftaran'].replace('', 'TIDAK DIKETAHUI')
            
            # Validate tahun column
            if df['tahun'].isnull().any():
                flash("Kolom TAHUN tidak boleh kosong.")
                conn.close()
                os.remove(filepath)
                return redirect(url_for('data_calon_mahasiswa'))
            
            # Validate tahun format (must be 4 digits)
            invalid_tahun = df[~df['tahun'].astype(str).str.match(r'^\d{4}$')]['tahun'].unique()
            if len(invalid_tahun) > 0:
                flash(f"Format TAHUN tidak valid: {', '.join(map(str, invalid_tahun))}. Harus 4 digit angka.")
                conn.close()
                os.remove(filepath)
                return redirect(url_for('data_calon_mahasiswa'))
            
            # Validate status values
            valid_status = ['LULUS', 'DAFTAR ULANG']
            invalid_status = df[~df['status'].isin(valid_status)]['status'].unique()
            if len(invalid_status) > 0:
                flash(f"Status tidak valid: {', '.join(invalid_status)}. Harus: LULUS atau DAFTAR ULANG")
                conn.close()
                os.remove(filepath)
                return redirect(url_for('data_calon_mahasiswa'))
            
            df.to_sql('students', conn, if_exists='append', index=False)

            conn.execute('DELETE FROM student_files WHERE filename LIKE ?', (f'{year}.%',))
            conn.execute('INSERT INTO student_files (filename, filepath) VALUES (?, ?)',
                         (filename, filepath))
            conn.commit()

            upload_info = {
                'filename': filename,
                'filetype': file.mimetype,
                'num_records': len(df)
            }
            flash(f"Data dari tahun {year} telah berhasil diunggah.")
            
            students = conn.execute('SELECT * FROM students').fetchall()
            conn.close()
            return render_template('data_calon_mahasiswa.html', students=students, upload_info=upload_info)

        except Exception as e:
            flash(f"An error occurred: {e}")
            conn.close()
            return redirect(url_for('data_calon_mahasiswa'))

    conn.close()
    return redirect(url_for('data_calon_mahasiswa'))

@app.route('/api/student/<int:student_id>')
def get_student_detail(student_id):
    conn = get_db_connection()
    student = conn.execute('SELECT * FROM students WHERE id = ?', (student_id,)).fetchone()
    conn.close()
    
    if student:
        return jsonify({
            'id': student['id'],
            'no': student['no'],
            'nama': student['nama'],
            'no_pendaftaran': student['no_pendaftaran'],
            'tgl_daftar': student['tgl_daftar'],
            'jenis_kelamin': student['jenis_kelamin'],
            'gel': student['gel'],
            'jurusan_1': student['jurusan_1'],
            'jurusan_2': student['jurusan_2'],
            'jurusan_3': student['jurusan_3'],
            'asal_kec': student['asal_kec'],
            'asal_kab': student['asal_kab'],
            'asal_prov': student['asal_prov'],
            'asal_sekolah': student['asal_sekolah'],
            'tahun_lulus_sekolah': student['tahun_lulus_sekolah'],
            'jurusan_sekolah': student['jurusan_sekolah'],
            'jalur_daftar': student['jalur_daftar'],
            'kelas_kuliah': student['kelas_kuliah'],
            'nama_ortu': student['nama_ortu'],
            'kontak_ortu': student['kontak_ortu'],
            'info_dari': student['info_dari'],
            'direkomendasikan_oleh': student['direkomendasikan_oleh'],
            'kontak': student['kontak'],
            'hubungan': student['hubungan'],
            'mengundurkan_diri': student['mengundurkan_diri'],
            'alasan_mengundurkan_diri': student['alasan_mengundurkan_diri'],
            'pindah_dari_prodi': student['pindah_dari_prodi'],
            'upload_berkas': student['upload_berkas'],
            'status': student['status'],
            'tahun': student['tahun']
        })
    else:
        return jsonify({'error': 'Student not found'}), 404

@app.route('/laporan_dan_statistik')
def laporan_dan_statistik():
    conn = get_db_connection()
    reports = conn.execute('SELECT * FROM laporan ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('laporan_dan_statistik.html', reports=reports)

@app.route('/pemetaan_wilayah')
def pemetaan_wilayah():
    """Route untuk menampilkan pemetaan wilayah dengan hasil prediksi terbaru"""
    try:
        conn = get_db_connection()
        
        # Ambil hasil analisis prediksi terbaru
        latest_analysis = conn.execute('''
            SELECT * FROM prediction_analysis 
            WHERE status = 'COMPLETED'
            ORDER BY created_at DESC 
            LIMIT 1
        ''').fetchone()
        
        conn.close()
        
        print(f"=== PEMETAAN WILAYAH ROUTE DEBUG ===")
        print(f"Latest analysis found: {bool(latest_analysis)}")
        
        if latest_analysis:
            print(f"Analysis ID: {latest_analysis['id']}")
            print(f"Analysis Name: {latest_analysis['analysis_name']}")
            
            # Parse model results
            model_results = json.loads(latest_analysis['model_results']) if latest_analysis['model_results'] else None
            print(f"Model results parsed: {bool(model_results)}")
            
            if model_results:
                print(f"Regions count: {len(model_results.get('regions', []))}")
                if model_results.get('regions'):
                    print(f"First region: {model_results['regions'][0]['name']}")
            
            analysis_info = {
                'id': latest_analysis['id'],
                'name': latest_analysis['analysis_name'],
                'target_year': latest_analysis['target_year'],
                'date': latest_analysis['analysis_date']
            }
            
            print(f"Rendering template with data...")
            return render_template('pemetaan_wilayah.html', 
                                 prediction_data=model_results,
                                 analysis_info=analysis_info)
        else:
            print("No analysis found - rendering without data")
            # Tidak ada data prediksi
            return render_template('pemetaan_wilayah.html')
            
    except Exception as e:
        print(f"Error in pemetaan_wilayah route: {str(e)}")
        import traceback
        traceback.print_exc()
        # Fallback ke template tanpa data
        return render_template('pemetaan_wilayah.html')

@app.route('/pemetaan_wilayah_debug')
def pemetaan_wilayah_debug():
    """Route debug untuk menguji pemetaan wilayah"""
    try:
        conn = get_db_connection()
        
        # Ambil hasil analisis prediksi terbaru
        latest_analysis = conn.execute('''
            SELECT * FROM prediction_analysis 
            WHERE status = 'COMPLETED'
            ORDER BY created_at DESC 
            LIMIT 1
        ''').fetchone()
        
        conn.close()
        
        if latest_analysis:
            # Parse model results
            model_results = json.loads(latest_analysis['model_results']) if latest_analysis['model_results'] else None
            
            return render_template('pemetaan_wilayah_debug.html', 
                                 prediction_data=model_results,
                                 analysis_info={
                                     'id': latest_analysis['id'],
                                     'name': latest_analysis['analysis_name'],
                                     'target_year': latest_analysis['target_year'],
                                     'date': latest_analysis['analysis_date']
                                 })
        else:
            return render_template('pemetaan_wilayah_debug.html')
            
    except Exception as e:
        return f"Error: {str(e)}"

@app.route('/pemetaan_wilayah_fixed')
def pemetaan_wilayah_fixed():
    """Route untuk template pemetaan wilayah yang sudah diperbaiki"""
    try:
        conn = get_db_connection()
        
        # Ambil hasil analisis prediksi terbaru
        latest_analysis = conn.execute('''
            SELECT * FROM prediction_analysis 
            WHERE status = 'COMPLETED'
            ORDER BY created_at DESC 
            LIMIT 1
        ''').fetchone()
        
        conn.close()
        
        print(f"=== PEMETAAN WILAYAH FIXED ROUTE ===")
        print(f"Latest analysis found: {bool(latest_analysis)}")
        
        if latest_analysis:
            print(f"Analysis ID: {latest_analysis['id']}")
            
            # Parse model results
            model_results = json.loads(latest_analysis['model_results']) if latest_analysis['model_results'] else None
            print(f"Model results parsed: {bool(model_results)}")
            
            if model_results:
                print(f"Regions count: {len(model_results.get('regions', []))}")
            
            return render_template('pemetaan_wilayah_fixed.html', 
                                 prediction_data=model_results,
                                 analysis_info={
                                     'id': latest_analysis['id'],
                                     'name': latest_analysis['analysis_name'],
                                     'target_year': latest_analysis['target_year'],
                                     'date': latest_analysis['analysis_date']
                                 })
        else:
            print("No analysis found")
            return render_template('pemetaan_wilayah_fixed.html')
            
    except Exception as e:
        print(f"Error: {str(e)}")
        return f"Error: {str(e)}"

@app.route('/logout')
def logout():
    return redirect(url_for('login'))

@app.route('/download_template')
def download_template():
    return send_from_directory('app/static/templates', 'template_data_calon_mahasiswa.xlsx', as_attachment=True)

@app.route('/delete_student_file/<int:file_id>', methods=['POST'])
def delete_student_file(file_id):
    conn = get_db_connection()
    
    # Get file info
    file_info = conn.execute('SELECT * FROM student_files WHERE id = ?', (file_id,)).fetchone()
    if not file_info:
        conn.close()
        flash('File tidak ditemukan.')
        return redirect(url_for('dashboard'))
    
    filename = file_info['filename']
    year = filename.split('.')[0]  # Extract year from filename
    
    # Delete file from filesystem
    filepath = file_info['filepath']
    if os.path.exists(filepath):
        os.remove(filepath)
    
    # Delete related student data
    conn.execute('DELETE FROM students WHERE tahun = ?', (year,))
    
    # Delete file record
    conn.execute('DELETE FROM student_files WHERE id = ?', (file_id,))
    
    conn.commit()
    conn.close()
    
    flash(f'Data untuk tahun {year} berhasil dihapus.')
    return redirect(url_for('dashboard'))

@app.route('/download_student_file/<int:file_id>')
def download_student_file(file_id):
    conn = get_db_connection()
    file_info = conn.execute('SELECT * FROM student_files WHERE id = ?', (file_id,)).fetchone()
    conn.close()
    
    if not file_info:
        flash('File tidak ditemukan.')
        return redirect(url_for('dashboard'))
    
    return send_from_directory('uploads', file_info['filename'], as_attachment=True)

# Routes for laporan dan statistik
@app.route('/unggah_laporan', methods=['POST'])
def unggah_laporan():
    if 'file' not in request.files:
        flash('Tidak ada file yang dipilih.')
        return redirect(url_for('laporan_dan_statistik'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('Tidak ada file yang dipilih.')
        return redirect(url_for('laporan_dan_statistik'))
    
    if file and file.filename.endswith('.pdf'):
        filename = file.filename
        filepath = os.path.join('uploads', filename)
        file.save(filepath)
        
        conn = get_db_connection()
        conn.execute('INSERT INTO laporan (filename, filepath) VALUES (?, ?)', 
                    (filename, filepath))
        conn.commit()
        conn.close()
        
        flash('Laporan berhasil diunggah.')
    else:
        flash('Hanya file PDF yang diperbolehkan.')
    
    return redirect(url_for('laporan_dan_statistik'))

@app.route('/lihat_laporan/<int:laporan_id>')
def lihat_laporan(laporan_id):
    conn = get_db_connection()
    laporan = conn.execute('SELECT * FROM laporan WHERE id = ?', (laporan_id,)).fetchone()
    conn.close()
    
    if not laporan:
        flash('Laporan tidak ditemukan.')
        return redirect(url_for('laporan_dan_statistik'))
    
    return send_from_directory('uploads', laporan['filename'])

@app.route('/unduh_laporan/<int:laporan_id>')
def unduh_laporan(laporan_id):
    conn = get_db_connection()
    laporan = conn.execute('SELECT * FROM laporan WHERE id = ?', (laporan_id,)).fetchone()
    conn.close()
    
    if not laporan:
        flash('Laporan tidak ditemukan.')
        return redirect(url_for('laporan_dan_statistik'))
    
    return send_from_directory('uploads', laporan['filename'], as_attachment=True)

@app.route('/hapus_laporan/<int:laporan_id>', methods=['POST'])
def hapus_laporan(laporan_id):
    conn = get_db_connection()
    
    laporan = conn.execute('SELECT * FROM laporan WHERE id = ?', (laporan_id,)).fetchone()
    if laporan:
        filepath = laporan['filepath']
        if os.path.exists(filepath):
            os.remove(filepath)
        
        conn.execute('DELETE FROM laporan WHERE id = ?', (laporan_id,))
        conn.commit()
    
    conn.close()
    flash('Laporan berhasil dihapus.')
    return redirect(url_for('laporan_dan_statistik'))

# ===== ROUTES UNTUK FITUR PREDIKSI POTENSI =====

@app.route('/run_prediction_analysis', methods=['POST'])
def run_prediction_analysis_route():
    """Route untuk menjalankan analisis prediksi"""
    try:
        data = request.get_json()
        target_year = data.get('target_year')
        analysis_name = data.get('analysis_name')
        
        if not target_year or not analysis_name:
            return jsonify({
                'success': False,
                'message': 'Target year dan nama analisis harus diisi!'
            }), 400
        
        # Jalankan analisis prediksi komprehensif
        result = run_comprehensive_prediction_analysis(target_year)
        
        if not result['success']:
            return jsonify(result), 400
        
        # Simpan hasil ke database
        conn = get_db_connection()
        try:
            # Pastikan tabel prediction_analysis ada
            conn.execute('''
                CREATE TABLE IF NOT EXISTS prediction_analysis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    target_year INTEGER NOT NULL,
                    analysis_name TEXT NOT NULL,
                    analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'COMPLETED',
                    model_results TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Simpan hasil analisis
            model_results_json = json.dumps(result['data'])
            cursor = conn.execute('''
                INSERT INTO prediction_analysis 
                (target_year, analysis_name, model_results, status) 
                VALUES (?, ?, ?, ?)
            ''', (target_year, analysis_name, model_results_json, 'COMPLETED'))
            
            analysis_id = cursor.lastrowid
            conn.commit()
            
            return jsonify({
                'success': True,
                'message': 'Analisis prediksi berhasil dijalankan!',
                'analysis_id': analysis_id,
                'data': result['data']
            })
            
        except Exception as e:
            conn.rollback()
            return jsonify({
                'success': False,
                'message': f'Gagal menyimpan hasil analisis: {str(e)}'
            }), 500
        finally:
            conn.close()
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Terjadi kesalahan: {str(e)}'
        }), 500

@app.route('/get_prediction_history')
def get_prediction_history():
    """Route untuk mengambil riwayat analisis prediksi"""
    try:
        conn = get_db_connection()
        
        # Pastikan tabel ada
        conn.execute('''
            CREATE TABLE IF NOT EXISTS prediction_analysis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_year INTEGER NOT NULL,
                analysis_name TEXT NOT NULL,
                analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'COMPLETED',
                model_results TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        history = conn.execute('''
            SELECT id, target_year, analysis_name, analysis_date, status 
            FROM prediction_analysis 
            ORDER BY created_at DESC
        ''').fetchall()
        
        conn.close()
        
        # Convert to list of dictionaries
        history_list = []
        for row in history:
            history_list.append({
                'id': row['id'],
                'target_year': row['target_year'],
                'analysis_name': row['analysis_name'],
                'analysis_date': row['analysis_date'],
                'status': row['status']
            })
        
        return jsonify(history_list)
        
    except Exception as e:
        return jsonify([]), 500

@app.route('/view_prediction_result/<int:analysis_id>')
def view_prediction_result(analysis_id):
    """Route untuk melihat hasil analisis prediksi di pemetaan wilayah"""
    try:
        conn = get_db_connection()
        
        analysis = conn.execute('''
            SELECT * FROM prediction_analysis WHERE id = ?
        ''', (analysis_id,)).fetchone()
        
        conn.close()
        
        if not analysis:
            flash('Hasil analisis tidak ditemukan.')
            return redirect(url_for('prediksi_potensi'))
        
        # Parse model results
        model_results = json.loads(analysis['model_results']) if analysis['model_results'] else None
        
        return render_template('pemetaan_wilayah.html', 
                             prediction_data=model_results,
                             analysis_info={
                                 'id': analysis['id'],
                                 'name': analysis['analysis_name'],
                                 'target_year': analysis['target_year'],
                                 'date': analysis['analysis_date']
                             })
        
    except Exception as e:
        flash(f'Terjadi kesalahan: {str(e)}')
        return redirect(url_for('prediksi_potensi'))

@app.route('/delete_prediction_result/<int:analysis_id>', methods=['DELETE'])
def delete_prediction_result(analysis_id):
    """Route untuk menghapus hasil analisis prediksi"""
    try:
        conn = get_db_connection()
        
        # Cek apakah analisis ada
        analysis = conn.execute('''
            SELECT id FROM prediction_analysis WHERE id = ?
        ''', (analysis_id,)).fetchone()
        
        if not analysis:
            return jsonify({
                'success': False,
                'message': 'Hasil analisis tidak ditemukan.'
            }), 404
        
        # Hapus analisis
        conn.execute('DELETE FROM prediction_analysis WHERE id = ?', (analysis_id,))
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Hasil analisis berhasil dihapus.'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Terjadi kesalahan: {str(e)}'
        }), 500

if __name__ == '__main__':
    app.run(debug=True)
