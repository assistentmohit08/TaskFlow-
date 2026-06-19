const API_BASE = '/api/v1';

function getToken() { return localStorage.getItem('access_token'); }

function setToken(token) { localStorage.setItem('access_token', token); }

function clearToken() { localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user'); }

async function apiRequest(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    const token = getToken();
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers,
    };
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const response = await fetch(url, {...options, headers });
    if (response.status === 401) {
        clearToken();
        window.location.hash = '#login';
        throw new Error('Session expired. Please login again.');
    }
    let data;
    const contentType = response.headers.get('content-type');
    if (contentType && contentType.includes('application/json')) {
        data = await response.json();
    } else {
        data = await response.text();
    }
    if (!response.ok) {
        const msg = data.error || data.message || 'An error occurred';
        throw new Error(msg);
    }
    return data;
}

function apiGet(endpoint) { return apiRequest(endpoint, { method: 'GET' }); }

function apiPost(endpoint, body) { return apiRequest(endpoint, { method: 'POST', body: JSON.stringify(body) }); }

function apiPut(endpoint, body) { return apiRequest(endpoint, { method: 'PUT', body: JSON.stringify(body) }); }

function apiPatch(endpoint, body) { return apiRequest(endpoint, { method: 'PATCH', body: JSON.stringify(body) }); }

function apiDelete(endpoint) { return apiRequest(endpoint, { method: 'DELETE' }); }

async function apiUploadFile(endpoint, file) {
    const url = `${API_BASE}${endpoint}`;
    const token = getToken();
    const formData = new FormData();
    formData.append('file', file);
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData,
    });
    if (!response.ok) {
        const data = await response.json();
        throw new Error(data.error || 'Upload failed');
    }
    return response.json();
}