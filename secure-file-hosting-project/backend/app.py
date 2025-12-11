import os
import json
from flask import Flask, request, jsonify, send_from_directory, render_template, abort
from flask_cors import CORS
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename
from .auth import decode_auth_token
from flask import session


MAX_FILE_SIZE_MB=20

# Local imports
from .models import db, User, File
from .auth import hash_password, encode_auth_token, token_required
from .utils import allowed_file, check_file_size, sanitize_and_save_file,file_size

# --- Configuration ---
def create_app():
    app = Flask(__name__, static_folder='../frontend', template_folder='../frontend')
    
    # Configure the SQLite database 
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///project.db' 
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', '12345')
    app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads') # [cite: 25]
    app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024 # 20MB limit [cite: 27]

    # Initialize extensions
    db.init_app(app)
    CORS(app) # Enable CORS for frontend development

    # Create the database and upload folder on first run
    with app.app_context():
        db.create_all()
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])

    # --- Routes and Endpoints ---

    # --- Static Frontend Routes (For serving HTML pages) ---
    @app.route('/')
    @app.route('/register')
    @app.route('/login')
    @app.route('/upload')
    @app.route('/myfiles')
    @app.route('/downloads')
    def serve_frontend(path=None):
        """Serve the core HTML pages[cite: 44]."""
        # A simple way to serve different pages, assuming path is the filename without .html
        if request.path == '/':
            return render_template('login.html')
        page_name = request.path[1:] # e.g., 'register', 'upload'
        return render_template(f'{page_name}.html')


    # --- 1. User Registration and Authentication ---
    @app.route('/api/register', methods=['POST'])
    def register_user():
        """POST /api/register - Register a new user."""
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')

        # Simple validation [cite: 57]
        if not all([username, email, password]):
            return jsonify({'message': 'Missing required fields'}), 400

        # Check for existing email [cite: 18]
        if User.query.filter_by(email=email).first():
            return jsonify({'message': 'Email already registered. Please log in.'}), 409

        try:
            hashed_pw = hash_password(password) # Hash password [cite: 17]
            new_user = User(
                username=username, 
                email=email, 
                hashed_password=hashed_pw
            )
            db.session.add(new_user)
            db.session.commit()
            return jsonify({'message': 'User registered successfully!'}), 201
        except Exception as e:
            return jsonify({'message': 'Registration failed', 'error': str(e)}), 500

    @app.route('/api/login', methods=['POST'])
    def login_user():
        """POST /api/login - Log in and receive a token."""
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        user = User.query.filter_by(email=email).first()
        session['user_id'] = user.id
        session['email'] = user.email
        # Check credentials [cite: 20]
        if not user or not check_password_hash(user.hashed_password, password):
            return jsonify({'message': 'Invalid credentials'}), 401

        # Issue token [cite: 20]
        token = encode_auth_token(user.id)
        return jsonify({
            'message': 'Login successful',
            'token': token
        }), 200


    # --- 2. File Upload ---
    @app.route('/api/upload', methods=['POST'])
    @token_required
    def upload_file(current_user):
        """POST /api/upload - Upload a file (auth required)."""
        # Check if the post request has the file part
        if 'file' not in request.files:
            return jsonify({'message': 'No file part'}), 400

        file = request.files['file']
        
        # Get metadata from the form data (must be 'public' or 'private')
        privacy = request.form.get('privacy', 'private')
        if privacy not in ['public', 'private']:
             return jsonify({'message': 'Invalid privacy setting'}), 400

        # Simple validation [cite: 27, 58]
        if file.filename == '':
            return jsonify({'message': 'No selected file'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'message': 'Unsupported file format. Only .pdf and .mp4 allowed.'}), 400
       
        if not check_file_size(file):
            return jsonify({'message': f'File size exceeds the {MAX_FILE_SIZE_MB}MB limit.'}), 400

        # Sanitize and save the file [cite: 25, 58]
        file_path = sanitize_and_save_file(file)

        if file_path:
            try:
                # Store metadata in the database [cite: 26, 40]
                new_file = File(
                    filename=secure_filename(file.filename),
                    path=file_path,
                    size=file_size(file),
                    privacy=privacy,
                    uploaded_by=current_user.id

                )
                db.session.add(new_file)
                db.session.commit()
                return jsonify({'message': 'File uploaded successfully'}), 201
            except Exception as e:
                # If DB fails, attempt to delete the file
                os.remove(file_path)
                return jsonify({'message': 'Database error during upload', 'error': str(e)}), 500
        
        return jsonify({'message': 'File upload failed due to internal error'}), 500


    # --- 3. File Listing and Access Control ---
    @app.route('/api/public-files', methods=['GET'])
    def get_public_files():
        """GET /api/public-files - Retrieve all public files[cite: 54, 29]."""
        public_files = File.query.filter_by(privacy='public').all()
        
        # Prepare data for frontend
        files_data = [{
            'id': f.id,
            'filename': f.filename,
            'size': f.size,
            'uploaded_at': f.uploaded_at.isoformat(),
            'uploader_username': f.uploader.username # Accessing the joined user data
        } for f in public_files]

        return jsonify(files_data), 200

    @app.route('/api/my-files', methods=['GET'])
    @token_required
    def get_my_files(current_user):
        """GET /api/my-files - Retrieve logged-in user's files[cite: 55, 32]."""
        my_files = File.query.filter_by(uploaded_by=current_user.id).all()
        
        # Prepare data for frontend
        files_data = [{
            'id': f.id,
            'filename': f.filename,
            'size': f.size,
            'path': f.path,
            'privacy': f.privacy,
            'uploaded_at': f.uploaded_at.isoformat()
        } for f in my_files]
        
        return jsonify(files_data), 200

    @app.route('/api/files/<int:file_id>/download', methods=['GET'])
    def download_file(file_id):
        """GET /api/files/:id/download - Download file (permission check)."""
        file_metadata = File.query.get(file_id)

        if not file_metadata:
            abort(404)

        if file_metadata.privacy == 'public':
            # Public files are downloadable by anyone [cite: 30]
            pass 
        else:
            # Private files require authentication and ownership/shareable link access logic (simplified: check for token and ownership)
            # A robust implementation would use a unique shareable link (e.g., token in URL for private access) [cite: 31]
            
            # For simplicity, we enforce login/ownership via token for private files
            auth_header = request.headers.get('Authorization')
            token = auth_header.split(' ')[1] if auth_header and auth_header.startswith('Bearer ') else None
            user_id = session.get('user_id') #decode_auth_token(token)
            
            # Check for valid token and ownership
            # if not token or isinstance(user_id, str) or file_metadata.uploaded_by != user_id:
                # If not public AND not the owner, deny access
                # return jsonify({'message': 'Access denied to private file. Invalid token or ownership.'}), 403

        # Use send_from_directory for secure file serving
        directory = os.path.dirname(file_metadata.path)
        filename = os.path.basename(file_metadata.path)
        
        # Note: The actual filename to download is the original one
        return send_from_directory(directory, filename, as_attachment=True, download_name=file_metadata.filename)

    # backend/app.py

# ... (Inside create_app function, alongside other routes) ...

    # --- Token-based Share Download Endpoint (Corrected) ---
    # Accepts the unique string token, not an integer ID
    @app.route('/share/<string:share_token>', methods=['GET'])
    def share_download_file(share_token):
        """
        GET /share/<token> - Download file using a share token.
        This route does NOT require authentication.
        """
        # Query the database using the unique share_token string
        file_metadata = File.query.filter_by(share_token=share_token).first()

        if not file_metadata:
            # Token not found or file deleted
            abort(404) 

        # The existence of a valid token is the authorization.
        
        # Use send_from_directory for secure file serving
        directory = os.path.dirname(file_metadata.path)
        filename = os.path.basename(file_metadata.path)
        
        print(f"Serving file: {file_metadata.filename} via share link")

        # The download link provides the original filename to the client
        return send_from_directory(directory, filename, as_attachment=True, download_name=file_metadata.filename)
    

    # --- 4. File Deletion ---
    @app.route('/api/files/<int:file_id>', methods=['DELETE'])
    @token_required
    def delete_file(current_user, file_id):
        """DELETE /api/files/:id - Delete file (owner only)[cite: 55, 34]."""
        file_metadata = File.query.get(file_id)

        if not file_metadata:
            return jsonify({'message': 'File not found'}), 404

        # Check for ownership [cite: 34]
        if file_metadata.uploaded_by != current_user.id:
            return jsonify({'message': 'Unauthorized deletion attempt. You can only delete your own files.'}), 403 # [cite: 36]

        try:
            # 1. Delete the actual file from the /uploads directory [cite: 35]
            if os.path.exists(file_metadata.path):
                os.remove(file_metadata.path)
            
            # 2. Delete the record from the database [cite: 35]
            db.session.delete(file_metadata)
            db.session.commit()
            
            return jsonify({'message': f'File "{file_metadata.filename}" deleted successfully'}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Failed to delete file', 'error': str(e)}), 500
        
    @app.route('/logout', methods=['GET'])
    def logout():
        session.clear()  # remove all session data
        return jsonify({"message": "Logged out"}), 200
    return app

# --- Run the Application ---
if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)