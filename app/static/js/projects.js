async function loadProjects() {
    const container = document.getElementById('projects-list');
    container.innerHTML = '<p>Loading...</p>';
    try {
        const projects = await apiGet('/projects');
        if (projects.length === 0) {
            container.innerHTML = '<p>No projects yet. Create one!</p>';
            return;
        }
        container.innerHTML = '';
        projects.forEach(proj => {
            const card = document.createElement('div');
            card.className = 'project-card';
            card.innerHTML = `
                <h3>${proj.name}</h3>
                <p>${proj.description || ''}</p>
                <small>Owner: ${proj.owner ? proj.owner.name : 'Unknown'}</small>
            `;
            card.addEventListener('click', () => showProjectDetail(proj.id));
            container.appendChild(card);
        });
    } catch (err) {
        container.innerHTML = `<p class="error-msg">${err.message}</p>`;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const modal = document.getElementById('create-project-modal');
    const openBtn = document.getElementById('create-project-btn');
    const closeSpan = modal.querySelector('.close');
    const form = document.getElementById('create-project-form');

    openBtn.addEventListener('click', () => modal.classList.remove('hidden'));
    closeSpan.addEventListener('click', () => modal.classList.add('hidden'));
    modal.addEventListener('click', (e) => { if (e.target === modal) modal.classList.add('hidden'); });

    form.addEventListener('submit', async(e) => {
        e.preventDefault();
        const name = document.getElementById('project-name').value;
        const description = document.getElementById('project-desc').value;
        try {
            await apiPost('/projects', { name, description });
            modal.classList.add('hidden');
            form.reset();
            loadProjects();
        } catch (err) {
            alert(err.message);
        }
    });
});

async function loadProjectDetail(projectId) {
    const container = document.getElementById('project-detail-content');
    if (!container) return console.error('Missing project-detail-content');
    container.innerHTML = '<p>Loading...</p>';
    try {
        const project = await apiGet(`/projects/${projectId}`);

        // Build HTML
        let html = '';
        // Header
        html += `
            <div id="project-header">
                <h2>${project.name}</h2>
                <p>${project.description || ''}</p>
                <small>Owner: ${project.owner ? project.owner.name : 'Unknown'}</small>
            </div>
        `;
        // Members
        html += `<div id="members-section"><h4>Members</h4><div id="members-list">`;
        if (project.members && project.members.length) {
            html += project.members.map(m => `<span class="member-tag">${m.name} (${m.email})</span>`).join('');
        } else {
            html += '<p>No members</p>';
        }
        html += `</div><div style="margin-top:0.5rem;">
            <input type="email" id="add-member-email" placeholder="Email to add" />
            <button id="add-member-btn">Add</button>
        </div></div>`;

        // Tasks
        html += `<div id="tasks-section"><h4>Tasks</h4><button id="create-task-btn" class="success">+ New Task</button><div id="tasks-list"></div></div>`;

        // Files
        html += `<div id="files-section"><h4>Attachments</h4><div style="display:flex; gap:0.5rem; align-items:center;">
            <input type="file" id="file-input" /><button id="upload-file-btn">Upload</button>
        </div><div id="files-list"></div></div>`;

        // Chat
        html += `<div id="chat-section"><h4>Chat</h4><div id="chat-messages" style="height:200px; overflow-y:auto; border:1px solid #ccc; padding:0.5rem; margin:0.5rem 0;"></div>
            <div style="display:flex; gap:0.5rem;">
                <input type="text" id="chat-input" placeholder="Type a message..." style="flex:1;" />
                <button id="chat-send-btn">Send</button>
            </div>
        </div>`;

        // Task modal (hidden)
        html += `
            <div id="create-task-modal" class="modal hidden">
                <div class="modal-content">
                    <span class="close">&times;</span>
                    <h3>Create Task</h3>
                    <form id="create-task-form">
                        <input type="text" id="task-title" placeholder="Title" required />
                        <textarea id="task-desc" placeholder="Description"></textarea>
                        <input type="date" id="task-due" />
                        <select id="task-assignee"><option value="">Unassigned</option></select>
                        <button type="submit" class="success">Create</button>
                    </form>
                </div>
            </div>
        `;

        container.innerHTML = html;

        // Now attach listeners and load data
        // Populate assignee dropdown
        populateAssigneeDropdown(project.members || []);
        // Load tasks
        await loadTasks(projectId);
        // Load files
        await loadFiles(projectId);
        // Init chat
        initChat(projectId);
        // Setup member add
        setupMemberAdd(projectId);
        // Setup file upload
        setupFileUpload(projectId);
        // Setup task create
        setupTaskCreate(projectId);

        // Back button
        document.getElementById('back-to-dashboard').addEventListener('click', () => showDashboard());

        window.currentProjectId = projectId;
    } catch (err) {
        container.innerHTML = `<p class="error-msg">${err.message}</p>`;
    }
}

function populateAssigneeDropdown(members) {
    const select = document.getElementById('task-assignee');
    if (!select) return;
    select.innerHTML = '<option value="">Unassigned</option>';
    members.forEach(m => {
        const opt = document.createElement('option');
        opt.value = m.id;
        opt.textContent = m.name;
        select.appendChild(opt);
    });
}

function setupMemberAdd(projectId) {
    const btn = document.getElementById('add-member-btn');
    const input = document.getElementById('add-member-email');
    if (!btn || !input) return;
    btn.onclick = async() => {
        const email = input.value.trim();
        if (!email) return alert('Enter email');
        try {
            await apiPost(`/projects/${projectId}/members`, { email });
            input.value = '';
            alert('Member added');
            loadProjectDetail(projectId);
        } catch (err) {
            alert(err.message);
        }
    };
}