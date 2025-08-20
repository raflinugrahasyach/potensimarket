"""
Updated Excel validation module for student data upload
Validates Excel file headers against the correct template structure
"""

import pandas as pd
import os
from datetime import datetime

def get_correct_template_headers():
    """
    Get the list of expected template headers as specified by user
    
    Returns:
        list: List of expected header names
    """
    return [
        'NO', 'NAMA', 'NO. PENDAFTARAN', 'TGL. DAFTAR', 'JENIS KELAMIN', 
        'GEL.', 'JURUSAN 1', 'JURUSAN 2', 'JURUSAN 3', 'ASAL KEC.', 
        'ASAL KAB.', 'ASAL PROV.', 'ASAL SEKOLAH', 'TAHUN LULUS SEKOLAH', 
        'JURUSAN SEKOLAH', 'JALUR DAFTAR', 'KELAS KULIAH', 'NAMA ORTU', 
        'KONTAK ORTU', 'MENDAPATKAN INFORMASI DARI', 'NAMA REKOM', 
        'KONTAK REKOM', 'HUBUNGAN REKOM', 'MENGUNDURKAN DIRI', 
        'ALASAN MENGUNDURKAN DIRI', 'PINDAH DARI PRODI', 'UPLOAD BERKAS', 
        'LULUS', 'DAFTAR ULANG', 'TAHUN'
    ]

def validate_excel_headers_correct(filepath):
    """
    Validate Excel file headers against the correct template structure
    
    Args:
        filepath (str): Path to the Excel file to validate
        
    Returns:
        tuple: (is_valid, message, expected_headers, actual_headers)
    """
    
    expected_headers = get_correct_template_headers()
    
    try:
        # Read the Excel file to get headers
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath, nrows=0)  # Read only headers
        elif filepath.endswith(('.xls', '.xlsx')):
            df = pd.read_excel(filepath, nrows=0)  # Read only headers
        else:
            return False, "Unsupported file format", expected_headers, []
        
        actual_headers = list(df.columns)
        
        # Check for required headers
        required_headers = ['NAMA', 'NO. PENDAFTARAN', 'LULUS', 'DAFTAR ULANG', 'TAHUN']
        missing_required = [header for header in required_headers if header not in actual_headers]
        
        if missing_required:
            return False, f"Missing required headers: {', '.join(missing_required)}", expected_headers, actual_headers
        
        # Check if LULUS column has valid values
        if filepath.endswith('.csv'):
            df_full = pd.read_csv(filepath)
        elif filepath.endswith(('.xls', '.xlsx')):
            df_full = pd.read_excel(filepath)
        
        # Validate TAHUN column
        if 'TAHUN' in df_full.columns:
            invalid_tahun = df_full[~df_full['TAHUN'].astype(str).str.match(r'^\d{4}$')]['TAHUN'].dropna().unique()
            if len(invalid_tahun) > 0:
                return False, f"Invalid TAHUN values found: {', '.join(map(str, invalid_tahun))}. Must be 4-digit year", expected_headers, actual_headers
        
        # Note: Allow empty values for all columns except critical ones
        # Only validate truly mandatory columns
        mandatory_columns = ['NAMA', 'NO. PENDAFTARAN']
        for col in mandatory_columns:
            if col in df_full.columns:
                empty_values = df_full[df_full[col].isnull() | (df_full[col].astype(str).str.strip() == '')][col]
                if len(empty_values) > 0:
                    return False, f"Kolom {col} memiliki {len(empty_values)} nilai kosong. Harap diisi semua data.", expected_headers, actual_headers
        
        # Validate LULUS column
        if 'LULUS' in df_full.columns:
            valid_lulus = ['LULUS', 'TIDAK LULUS']
            invalid_lulus = df_full[~df_full['LULUS'].isin(valid_lulus + [None])]['LULUS'].dropna().unique()
            if len(invalid_lulus) > 0:
                return False, f"Invalid LULUS values found: {', '.join(invalid_lulus)}. Must be: LULUS or TIDAK LULUS", expected_headers, actual_headers
        
        # Validate DAFTAR ULANG column
        if 'DAFTAR ULANG' in df_full.columns:
            valid_daftar = ['SUDAH', 'BELUM']
            invalid_daftar = df_full[~df_full['DAFTAR ULANG'].isin(valid_daftar + [None])]['DAFTAR ULANG'].dropna().unique()
            if len(invalid_daftar) > 0:
                return False, f"Invalid DAFTAR ULANG values found: {', '.join(invalid_daftar)}. Must be: SUDAH or BELUM", expected_headers, actual_headers
        
        # Check for exact match
        if actual_headers != expected_headers:
            missing = [h for h in expected_headers if h not in actual_headers]
            extra = [h for h in actual_headers if h not in expected_headers]
            message = []
            if missing:
                message.append(f"Missing headers: {', '.join(missing)}")
            if extra:
                message.append(f"Extra headers: {', '.join(extra)}")
            return False, "; ".join(message), expected_headers, actual_headers
        
        return True, "All headers validated successfully", expected_headers, actual_headers
        
    except Exception as e:
        return False, f"Error reading file: {str(e)}", expected_headers, []

def fix_excel_file_correct(filepath):
    """
    Fix Excel file by ensuring all required columns exist with correct headers
    
    Args:
        filepath (str): Path to the Excel file to fix
        
    Returns:
        tuple: (success, message, fixed_filepath)
    """
    try:
        # Read the Excel file
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
        elif filepath.endswith(('.xls', '.xlsx')):
            df = pd.read_excel(filepath)
        else:
            return False, "Unsupported file format", None
        
        # Get expected headers
        expected_headers = get_correct_template_headers()
        
        # Create new DataFrame with correct headers
        new_df = pd.DataFrame(columns=expected_headers)
        
        # Map existing columns to new structure
        column_mapping = {
            'STATUS': 'LULUS',
            'status': 'LULUS',
            'Status': 'LULUS',
            'DAFTAR_ULANG': 'DAFTAR ULANG',
            'daftar_ulang': 'DAFTAR ULANG',
            'Daftar Ulang': 'DAFTAR ULANG',
            'DIREKOMENDASIKAN OLEH': 'NAMA REKOM',
            'direkomendasikan_oleh': 'NAMA REKOM',
            'KONTAK': 'KONTAK REKOM',
            'kontak': 'KONTAK REKOM',
            'HUBUNGAN': 'HUBUNGAN REKOM',
            'hubungan': 'HUBUNGAN REKOM',
            'TAHUN': 'TAHUN',
            'tahun': 'TAHUN',
            'Tahun': 'TAHUN'
        }
        
        # Copy data from old columns to new structure
        for new_col in expected_headers:
            # Check if column exists directly
            if new_col in df.columns:
                new_df[new_col] = df[new_col]
            # Check for mapped columns
            elif new_col in column_mapping:
                old_col = column_mapping[new_col]
                if old_col in df.columns:
                    new_df[new_col] = df[old_col]
            else:
                # Add empty column
                new_df[new_col] = ''
        
        # Save fixed file
        directory = os.path.dirname(filepath)
        filename = os.path.basename(filepath)
        name, ext = os.path.splitext(filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        fixed_filename = f"{name}_fixed_{timestamp}{ext}"
        fixed_filepath = os.path.join(directory, fixed_filename)
        
        if ext.lower() == '.csv':
            new_df.to_csv(fixed_filepath, index=False)
        else:
            new_df.to_excel(fixed_filepath, index=False)
        
        return True, f"File fixed successfully. Saved as: {fixed_filename}", fixed_filepath
        
    except Exception as e:
        return False, f"Error fixing file: {str(e)}", None

if __name__ == "__main__":
    # Test the functions
    template_dir = 'app/static/templates'
    template_file = os.path.join(template_dir, 'template_data_calon_mahasiswa.xlsx')
    
    if os.path.exists(template_file):
        is_valid, message, expected, actual = validate_excel_headers_correct(template_file)
        print(f"Validation result: {is_valid}")
        print(f"Message: {message}")
        if not is_valid:
            print(f"Expected: {expected}")
            print(f"Actual: {actual}")
    else:
        print("Template file not found")
