async function loadTasks(projectId) {
    const container = document.getElementById('tasks-list');
    if (!container) return;
    container.innerHTML = '<p>Loading tasks...</p>';
    try {
        const tasks = await apiGet(`/projects/${projectId}/tasks`);
        if (tasks.length === 0) {
            container.innerHTML = '<p>No tasks yet.</p>';
            return;
        }
        container.innerHTML = '';
        tasks.forEach(task => {
                    const item = document.createElement('div');
                    item.className = 'task-item';
                    const statusClass = task.status === 'done' ? 'done' : (task.status === 'in_progress' ? 'in_progress' : '');
                    item.innerHTML = `
                <div>
                    <span class="task-title">${task.title}</span>
                    <span class="task-status ${statusClass}">${task.status.replace('_', ' ')}</span>
                    ${task.assignee ? `- Assigned to: ${task.assignee.name}` : ''}
                    ${task.due_date ? `- Due: ${new Date(task.due_date).toLocaleDateString()}` : ''}
                </div>
                <div>
                    <select class="task-status-select" data-task-id="${task.id}">
                        <option value="todo" ${task.status === 'todo' ? 'selected' : ''}>To Do</option>
                        <option value="in_progress" ${task.status === 'in_progress' ? 'selected' : ''}>In Progress</option>
                        <option value="done" ${task.status === 'done' ? 'selected' : ''}>Done</option>
                    </select>
                    <button class="delete-task-btn danger" data-task-id="${task.id}">Delete</button>
                </div>
            `;
            container.appendChild(item);
        });

        // Status change
        document.querySelectorAll('.task-status-select').forEach(select => {
            select.addEventListener('change', async (e) => {
                const taskId = e.target.dataset.taskId;
                const newStatus = e.target.value;
                try {
                    await apiPatch(`/tasks/${taskId}/status`, { status: newStatus });
                    loadTasks(projectId);
                } catch (err) {
                    alert(err.message);
                }
            });
        });

        // Delete
        document.querySelectorAll('.delete-task-btn').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                if (!confirm('Delete this task?')) return;
                const taskId = e.target.dataset.taskId;
                try {
                    await apiDelete(`/tasks/${taskId}`);
                    loadTasks(projectId);
                } catch (err) {
                    alert(err.message);
                }
            });
        });
    } catch (err) {
        container.innerHTML = `<p class="error-msg">${err.message}</p>`;
    }
}

function setupTaskCreate(projectId) {
    const modal = document.getElementById('create-task-modal');
    const openBtn = document.getElementById('create-task-btn');
    if (!modal || !openBtn) return;
    const closeSpan = modal.querySelector('.close');
    const form = document.getElementById('create-task-form');

    openBtn.onclick = () => modal.classList.remove('hidden');
    closeSpan.onclick = () => modal.classList.add('hidden');
    modal.onclick = (e) => { if (e.target === modal) modal.classList.add('hidden'); };

    form.onsubmit = async (e) => {
        e.preventDefault();
        const title = document.getElementById('task-title').value;
        const description = document.getElementById('task-desc').value;
        const due_date = document.getElementById('task-due').value;
        const assignee_id = document.getElementById('task-assignee').value;

        try {
            await apiPost(`/projects/${projectId}/tasks`, {
                title,
                description,
                due_date: due_date || null,
                assignee_id: assignee_id ? parseInt(assignee_id) : null,
            });
            modal.classList.add('hidden');
            form.reset();
            loadTasks(projectId);
        } catch (err) {
            alert(err.message);
        }
    };
}