let socket = null;
let chatProjectId = null;

function initChat(projectId) {
    chatProjectId = projectId;
    const token = getToken();
    if (!token) return;

    if (socket) socket.disconnect();

    socket = io('/', {
        query: { token, project_id: projectId },
        transports: ['websocket'],
    });

    const messagesContainer = document.getElementById('chat-messages');
    const input = document.getElementById('chat-input');
    const sendBtn = document.getElementById('chat-send-btn');
    if (!messagesContainer || !input || !sendBtn) return;

    messagesContainer.innerHTML = '';

    socket.on('connect', () => console.log('Chat connected'));
    socket.on('connected', (data) => {
        console.log('Joined chat:', data);
        loadChatHistory(projectId);
    });
    socket.on('new_message', (data) => {
        appendMessage(data.user.name, data.content);
    });
    socket.on('error', (data) => {
        alert('Chat error: ' + data.message);
    });

    sendBtn.onclick = () => sendChatMessage();
    input.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendChatMessage();
    });

    function sendChatMessage() {
        const text = input.value.trim();
        if (!text) return;
        socket.emit('send_message', { content: text });
        input.value = '';
    }

    async function loadChatHistory(projectId) {
        try {
            const messages = await apiGet(`/projects/${projectId}/messages`);
            messages.forEach(msg => appendMessage(msg.user.name, msg.content));
        } catch (err) {
            console.error('Failed to load chat history:', err);
        }
    }

    function appendMessage(userName, content) {
        const div = document.createElement('div');
        div.className = 'message';
        div.innerHTML = `<span class="user">${userName}:</span> ${content}`;
        messagesContainer.appendChild(div);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
}

window.addEventListener('beforeunload', () => {
    if (socket) socket.disconnect();
});