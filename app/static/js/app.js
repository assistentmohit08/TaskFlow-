function showPage(pageId) {
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.getElementById(pageId).classList.add('active');
    const nav = document.getElementById('navbar');
    if (pageId === 'page-dashboard' || pageId === 'page-project-detail') {
        nav.style.display = 'flex';
    } else {
        nav.style.display = 'none';
    }
}

function showLogin() { showPage('page-login');
    window.location.hash = '#login'; }

function showRegister() { showPage('page-register');
    window.location.hash = '#register'; }

function showDashboard() { showPage('page-dashboard');
    window.location.hash = '#dashboard';
    loadProjects(); }

function showProjectDetail(projectId) { showPage('page-project-detail');
    window.location.hash = `#project/${projectId}`;
    loadProjectDetail(projectId); }

window.addEventListener('hashchange', () => {
    const hash = window.location.hash;
    if (hash === '#login' || !hash || hash === '#') showLogin();
    else if (hash === '#register') showRegister();
    else if (hash === '#dashboard') showDashboard();
    else if (hash.startsWith('#project/')) {
        const id = hash.split('/')[1];
        if (id) showProjectDetail(parseInt(id));
    }
});

document.addEventListener('DOMContentLoaded', () => {
    const token = getToken();
    if (token) {
        const user = JSON.parse(localStorage.getItem('user') || '{}');
        if (user.name) {
            document.getElementById('user-name').textContent = user.name;
            showDashboard();
            return;
        }
    }
    const hash = window.location.hash;
    if (hash === '#register') showRegister();
    else showLogin();
});

// expose for inline onclick
window.showProjectDetail = showProjectDetail;
window.showDashboard = showDashboard;