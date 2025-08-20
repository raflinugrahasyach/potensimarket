# Data Calon Mahasiswa Upload Template

## Overview

This repository contains a Flask application for managing student data with a comprehensive upload template for data calon mahasiswa.

## Features

- Comprehensive upload template with 30+ columns for student data
- Excel file upload support (.csv, .xls, .xlsx)
- Template validation for required columns
- Sample data for reference
- Easy-to-use interface for data management

## Installation

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Run the application: `python app.py`

## Usage

### Uploading Student Data

1. Navigate to the upload page
2. Select the year for the data
3. Upload your Excel file with the required template
4. The system will validate and process your data

### Template Structure

The Excel file must contain the following columns (in any order):

### Required Columns:

- **NO**: Unique identifier
- **NAMA**: Student name (required)
- **NO. PENDAFTARAN**: Registration number (required)
- **TGL. DAFTAR**: Registration date
- **JENIS KELAMIN**: Gender
- **GEL.**: Gelar
- **JURUSAN 1, 2, 3**: Study programs
- **ASAL KEC., KAB., PROV.**: Origin details
- **ASAL SEKOLAH**: School of origin
- **TAHUN LULUS SEKOLAH**: Graduation year
- **JURUSAN SEKOLAH**: School major
- **JALUR DAFTAR**: Registration pathway
- **KELAS KULIAH**: Class type
- **NAMA ORTU**: Parent name
- **KONTAK ORTU**: Parent contact
- **MENDAPATKAN INFORMASI DARI**: Information source
- **DIREKOMENDASIKAN OLEH**: Recommender
- **KONTAK**: Contact info
- **HUBUNGAN**: Relationship
- **MENGUNDURKAN DIRI**: Withdrawal status
- **ALASAN MENGUNDURKAN DIRI**: Withdrawal reason
- **PINDAH DARI PRODI**: Transfer from program
- **UPLOAD BERKAS**: Document upload
- **STATUS**: Status (LULUS or DAFTAR ULANG)

### Template File

Download the template file from:
`app/static/templates/template_data_calon_mahasiswa.xlsx`

## Usage Instructions

1. Download the template file
2. Fill in the required columns
3. Upload the file via the upload form
4. The system will validate and process your data

## Support

For support, please open an issue on GitHub or contact the development team.
