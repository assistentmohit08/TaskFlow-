async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    const errorDiv = document.getElementById('login-error');
    errorDiv.textContent = '';
    try {
        const data = await apiPost('/auth/login', { email, password });
        setToken(data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        localStorage.setItem('user', JSON.stringify(data.user));
        document.getElementById('user-name').textContent = data.user.name;
        showDashboard();
    } catch (err) {
        errorDiv.textContent = err.message;
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const name = document.getElementById('register-name').value;
    const email = document.getElementById('register-email').value;
    const password = document.getElementById('register-password').value;
    const errorDiv = document.getElementById('register-error');
    errorDiv.textContent = '';
    try {
        await apiPost('/auth/register', { name, email, password });
        alert('Registration successful! Please login.');
        showLogin();
    } catch (err) {
        errorDiv.textContent = err.message;
    }
}

function handleLogout() {
    clearToken();
    showLogin();
}

document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('register-form').addEventListener('submit', handleRegister);
    document.getElementById('logout-btn').addEventListener('click', handleLogout);
    document.getElementById('go-to-register').addEventListener('click', (e) => { e.preventDefault();
        showRegister(); });
    document.getElementById('go-to-login').addEventListener('click', (e) => { e.preventDefault();
        showLogin(); });
});