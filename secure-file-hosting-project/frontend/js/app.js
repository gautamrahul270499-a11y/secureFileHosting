// A simple utility to get the auth token from local storage [cite: 21]
const getToken = () => localStorage.getItem('auth_token');

const getHeaders = (isJson = true) => {
    const headers = {};

    if (isJson) {
        headers['Content-Type'] = 'application/json';
    }

    const token = getToken();

    if (token && token !== "null" && token !== "undefined") {
        headers['Authorization'] = `Bearer ${token}`;
    }

    return headers;
};

// --- 1. Registration and Login Handlers ---
const handleAuth = async (endpoint, data) => {
    try {
        const response = await fetch(`/api/${endpoint}`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (response.ok) {
            if (endpoint === 'login' && result.token) {
                // Store token securely [cite: 21]
                localStorage.setItem('auth_token', result.token); 
                alert(result.message);
                window.location.href = '/upload'; // Redirect to upload page after login [cite: 44]
            } else {
                alert(result.message);
                window.location.href = '/login'; // Redirect to login after successful register
            }
        } else {
            alert(`Error: ${result.message}`);
        }
    } catch (error) {
        console.error('Network Error:', error);
        alert('An error occurred. Check console for details.');
    }
};

// --- 2. File Upload Handler ---
const handleUpload = async (formData) => {
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            // Note: Don't set 'Content-Type' for FormData, the browser handles it
            headers: getHeaders(false), 
            body: formData
        });

        const result = await response.json();
        if (response.ok) {
            alert(result.message);
            document.getElementById('uploadForm').reset(); // Clear form
        } else {
            // Handle file size, format, or auth errors [cite: 27, 57]
            alert(`Upload Error: ${result.message}`); 
            if (response.status === 401) {
                window.location.href = '/login'; // Redirect if token is invalid
            }
        }
    } catch (error) {
        console.error('Upload Network Error:', error);
        alert('An error occurred during upload.');
    }
};

// --- 3. Listing Handlers (Public and My Files) ---
const fetchAndRenderFiles = async (endpoint, containerId, showControls = false) => {
    const container = document.getElementById(containerId);
    if (!container) return;
    try {
        const response = await fetch(endpoint, {
            headers: getHeaders()
        });
        
        const files = await response.json();
        if (!response.ok) {
            if (response.status === 401) {
                window.location.href = '/login'; // Token required for my-files
            }
            container.innerHTML = `<p>Error fetching files: ${files.message || response.statusText}</p>`;
            return;
        }

        if (files.length === 0) {
            container.innerHTML = '<p>No files found.</p>';
            return;
        }

        // Build the HTML table
        let html = '<table><thead><tr><th>Filename</th><th>Size (KB)</th><th>Date</th>';
        if (showControls) {
             html += '<th>Privacy</th><th>Action</th>';
        } else {
             html += '<th>Uploader</th><th>Download</th>';
        }
        html += '</tr></thead><tbody>';

        files.forEach(file => {
            const fileSizeKB = (file.size / 1024).toFixed(2);
            const date = new Date(file.uploaded_at).toLocaleDateString();
            

            html += `<tr>
                <td>${file.filename}</td>
                <td>${fileSizeKB}</td>
                <td>${date}</td>`;

            if (showControls) { // My Files dashboard [cite: 32]
                 html += `<td>${file.privacy}</td>
                 <td>
                   
                    <button onclick="downloadFile(${file.id})">Download</button>
                    <button onclick="deleteFile(${file.id})">Delete</button>
                 </td>`;
            } else { // Public Downloads page [cite: 29]
                 html += `<td>${file.uploader_username}</td>
                 <td><button onclick="downloadFile(${file.id})">Download</button></td>`;
            }
            html += `</tr>`;
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;

    } catch (error) {
        console.error('File Fetch Error:', error);
        container.innerHTML = '<p>A network error occurred while fetching files.</p>';
    }
};

// --- Download Action ---
const downloadFile = (fileId) => {
    // Downloads are handled by redirecting to the API endpoint
    const token = getToken();
    // For private files, the token is passed in the header, which is done automatically
    // by fetch. For public files, no token is strictly needed, but it's safe to use the same logic.
    window.location.href = `/api/files/${fileId}/download?token=${token}`; 
};

const copyFile = (fileId) => {
    // Downloads are handled by redirecting to the API endpoint
    const token = getToken();
    // For private files, the token is passed in the header, which is done automatically
    // by fetch. For public files, no token is strictly needed, but it's safe to use the same logic.
    window.location.href = `/api/files/${fileId}/share?token=${token}`; 
};


// --- 4. Deletion Handler ---
const deleteFile = async (fileId) => {
    if (!confirm('Are you sure you want to delete this file?')) return;

    try {
        const response = await fetch(`/api/files/${fileId}`, {
            method: 'DELETE',
            headers: getHeaders()
        });

        const result = await response.json();

        if (response.ok) {
            alert(result.message);
            // Refresh the My Files list after successful deletion
            await fetchAndRenderFiles('/api/my-files', 'myFilesContainer', true); 
        } else {
             // Handle unauthorized deletion [cite: 36]
             alert(`Deletion Error: ${result.message}`); 
        }

    } catch (error) {
        console.error('Delete Network Error:', error);
        alert('An error occurred during file deletion.');
    }
};


// --- Event Listeners and Page Initialization ---
window.onload = () => {
    const path = window.location.pathname;

    // Login page listener
    if (path === '/login') {
        document.getElementById('loginForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            const data = {
                email: e.target.email.value,
                password: e.target.password.value
            };
            handleAuth('login', data);
        });
    }
    
    // Register page listener
    if (path === '/register') {
        document.getElementById('registerForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            const data = {
                username: e.target.username.value,
                email: e.target.email.value,
                password: e.target.password.value
            };
            handleAuth('register', data);
        });
    }

    // Upload page listener
    if (path === '/upload') {
        if (!getToken()) {
            window.location.href = '/login'; // Ensure user is logged in
            return;
        }
        document.getElementById('uploadForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            handleUpload(formData);
        });
    }
    
    // Downloads page (Public Files)
    if (path === '/downloads') {
        fetchAndRenderFiles('/api/public-files', 'downloadsContainer', false);
    }

    // My Files page
    if (path === '/myfiles') {
        // alert(getToken());
        if (!getToken()) {
            window.location.href = '/login'; // Ensure user is logged in
            return;
        }
        fetchAndRenderFiles('/api/my-files', 'myFilesContainer', true);
    }
    
    // Logout function
    const logoutButton = document.getElementById('logoutButton');
   if (logoutButton) {
    logoutButton.addEventListener('click', async () => {

        // Call Flask logout endpoint to clear session
        await fetch('/logout', {
            method: 'GET',
            credentials: 'include' // important to send session cookie
        });

        // Remove JWT from localStorage
        localStorage.removeItem('auth_token');

        alert('Logged out successfully.');
        window.location.href = '/login';
    });
}
};