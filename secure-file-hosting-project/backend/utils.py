import os
import uuid
from werkzeug.utils import secure_filename
from flask import current_app

# Allowed file extensions and Max size [cite: 27]
ALLOWED_EXTENSIONS = {'pdf', 'mp4'}
MAX_FILE_SIZE_MB = 20
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

def allowed_file(filename):
    """Check if the file has an allowed extension[cite: 27]."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def check_file_size(file):
    """Check if the file size is within the limit[cite: 27]."""
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0) # Reset file pointer for reading
    return size <= MAX_FILE_SIZE_BYTES

def file_size(file):
    """Check if the file size is within the limit[cite: 27]."""
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0) # Reset file pointer for reading
    return size  # return size in KB

def sanitize_and_save_file(file):
    """
    Sanitizes the filename and saves the file to the uploads folder.
    Returns the secure path for storage in the DB. [cite: 58, 25]
    """
    if not file or not allowed_file(file.filename) or not check_file_size(file):
        # This check should ideally be done before calling this function, 
        # but including it here as a final safeguard.
        return None 
    
    # 1. Sanitize the original filename [cite: 58]
    original_filename = secure_filename(file.filename)
    
    # 2. Get the extension
    ext = original_filename.rsplit('.', 1)[1].lower()

    # 3. Create a unique, secure filename to prevent path traversal/overwrite
    unique_filename = str(uuid.uuid4()) + '.' + ext
    
    # 4. Define the full path
    upload_folder = current_app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)

    file_path = os.path.join(upload_folder, unique_filename)
    
    # 5. Save the file [cite: 25]
    file.save(file_path)
    
    # Return the secure path (relative to the app/uploads directory)
    return file_path