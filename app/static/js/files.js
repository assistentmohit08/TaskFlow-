async function loadFiles(projectId) {
    const container = document.getElementById('files-list');
    if (!container) return;
    container.innerHTML = '<p>Loading files...</p>';
    try {
        const tasks = await apiGet(`/projects/${projectId}/tasks`);
        let allFiles = [];
        for (const task of tasks) {
            const attachments = await apiGet(`/tasks/${task.id}/attachments`);
            allFiles = allFiles.concat(attachments.map(f => ({...f, taskTitle: task.title })));
        }
        if (allFiles.length === 0) {
            container.innerHTML = '<p>No files uploaded.</p>';
            return;
        }
        container.innerHTML = '';
        allFiles.forEach(file => {
                    const div = document.createElement('div');
                    div.className = 'file-item';
                    const isImage = file.filename.match(/\.(png|jpe?g|gif)$/i);
                    div.innerHTML = `
                <div>
                    <strong>${file.filename}</strong> (Task: ${file.taskTitle})
                    <a href="${file.file_url}" target="_blank">View</a>
                    ${isImage ? `<img src="${file.file_url}" alt="${file.filename}" style="max-width:100px; display:block; margin-top:5px;" />` : ''}
                    <button class="delete-file-btn danger" data-file-id="${file.id}">Delete</button>
                </div>
            `;
            container.appendChild(div);
        });

        document.querySelectorAll('.delete-file-btn').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                if (!confirm('Delete this file?')) return;
                const fileId = e.target.dataset.fileId;
                try {
                    await apiDelete(`/attachments/${fileId}`);
                    loadFiles(projectId);
                } catch (err) {
                    alert(err.message);
                }
            });
        });
    } catch (err) {
        container.innerHTML = `<p class="error-msg">${err.message}</p>`;
    }
}

function setupFileUpload(projectId) {
    const btn = document.getElementById('upload-file-btn');
    const input = document.getElementById('file-input');
    if (!btn || !input) return;
    btn.onclick = async () => {
        const file = input.files[0];
        if (!file) return alert('Select a file');
        const taskId = prompt('Enter Task ID to attach file to:');
        if (!taskId) return;
        try {
            await apiUploadFile(`/tasks/${taskId}/attachments`, file);
            input.value = '';
            loadFiles(projectId);
        } catch (err) {
            alert(err.message);
        }
    };
}