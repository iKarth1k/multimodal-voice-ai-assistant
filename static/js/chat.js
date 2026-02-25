// State
let sessionId = crypto.randomUUID();
let mediaRecorder;
let audioChunks = [];
let isRecording = false;
let isCanceled = false;
let recordingTimerInterval;
let recordingSeconds = 0;
let currentlyPlayingAudio = null;

// DOM Elements
const messagesContainer = document.getElementById('messagesContainer');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const micBtn = document.getElementById('micBtn');
const langIndicator = document.getElementById('langIndicator');
const inputPill = document.getElementById('inputPill');
const recordingUI = document.getElementById('recordingUI');
const recordingTimerEl = document.getElementById('recordingTimer');
const cancelRecordBtn = document.getElementById('cancelRecordBtn');

// Auto-scroll
function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Get formatted time (HH:MM AM/PM)
function getTimeString() {
    const now = new Date();
    let hours = now.getHours();
    let minutes = now.getMinutes();
    const ampm = hours >= 12 ? 'PM' : 'AM';
    hours = hours % 12;
    hours = hours ? hours : 12;
    minutes = minutes < 10 ? '0' + minutes : minutes;
    return `${hours}:${minutes} ${ampm}`;
}

function formatTimer(sec) {
    if (isNaN(sec)) return "0:00";
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s < 10 ? '0' + s : s}`;
}

// UI Helpers
function createMessageElement(text, role, audioUrl = null) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}`;

    let contentHtml = `<div class="message-content">`;

    if (text) {
        contentHtml += `<p>${text}</p>`;
    }

    if (audioUrl) {
        contentHtml += `
            <div class="custom-audio-player">
                <button class="play-pause-btn play-btn" title="Play">
                    <svg class="icon-play" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
                    <svg class="icon-pause hidden-btn" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>
                </button>
                <div class="audio-track-container">
                    <input type="range" class="audio-progress" value="0" min="0" max="100" step="0.1">
                    <div class="audio-meta">
                        <span class="audio-current-time">0:00</span>
                        <span class="audio-duration-text">--:--</span>
                    </div>
                </div>
                <audio src="${audioUrl}" style="display:none;" preload="metadata"></audio>
            </div>
        `;
    }

    contentHtml += `<span class="msg-time">${getTimeString()}</span></div>`;
    msgDiv.innerHTML = contentHtml;

    if (audioUrl) {
        bindAudioPlayerEvents(msgDiv);
    }

    return msgDiv;
}

function bindAudioPlayerEvents(msgDiv) {
    const audio = msgDiv.querySelector('audio');
    const playBtn = msgDiv.querySelector('.play-pause-btn');
    const iconPlay = msgDiv.querySelector('.icon-play');
    const iconPause = msgDiv.querySelector('.icon-pause');
    const progress = msgDiv.querySelector('.audio-progress');
    const currentTimeEl = msgDiv.querySelector('.audio-current-time');
    const durationEl = msgDiv.querySelector('.audio-duration-text');

    const setDurationText = () => {
        if (audio.duration && audio.duration !== Infinity && !isNaN(audio.duration)) {
            progress.max = audio.duration;
            durationEl.textContent = formatTimer(audio.duration);
        }
    };

    audio.addEventListener('loadedmetadata', setDurationText);
    audio.addEventListener('durationchange', setDurationText);

    audio.addEventListener('timeupdate', () => {
        if (!progress.matches(':active')) {
            progress.value = audio.currentTime;
            currentTimeEl.textContent = formatTimer(audio.currentTime);
        }
    });

    progress.addEventListener('input', () => {
        currentTimeEl.textContent = formatTimer(progress.value);
    });

    progress.addEventListener('change', () => {
        audio.currentTime = progress.value;
    });

    playBtn.addEventListener('click', () => {
        if (audio.paused) {
            if (currentlyPlayingAudio && currentlyPlayingAudio !== audio) {
                currentlyPlayingAudio.pause();
            }
            audio.play().catch(e => console.log("Audio playback error", e));
            currentlyPlayingAudio = audio;
        } else {
            audio.pause();
        }
    });

    audio.addEventListener('play', () => {
        iconPlay.classList.add('hidden-btn');
        iconPause.classList.remove('hidden-btn');
    });

    audio.addEventListener('pause', () => {
        iconPlay.classList.remove('hidden-btn');
        iconPause.classList.add('hidden-btn');
    });

    audio.addEventListener('ended', () => {
        iconPlay.classList.remove('hidden-btn');
        iconPause.classList.add('hidden-btn');
        progress.value = 0;
        currentTimeEl.textContent = "0:00";
        if (currentlyPlayingAudio === audio) currentlyPlayingAudio = null;
    });
}

function showTypingIndicator() {
    const div = document.createElement('div');
    div.className = 'message assistant typing';
    div.id = 'typingIndicator';
    div.innerHTML = `
        <div class="message-content">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    messagesContainer.appendChild(div);
    scrollToBottom();
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.remove();
}

// Toggle Mic/Send Button
function updateInputState() {
    if (isRecording) {
        micBtn.classList.add('hidden-btn');
        sendBtn.classList.remove('hidden-btn');
        return;
    }

    const text = messageInput.value.trim();
    if (text.length > 0) {
        micBtn.classList.add('hidden-btn');
        sendBtn.classList.remove('hidden-btn');
    } else {
        sendBtn.classList.add('hidden-btn');
        micBtn.classList.remove('hidden-btn');
    }
}

messageInput.addEventListener('input', updateInputState);

// API Calls
async function sendTextMessage(text) {
    if (!text.trim()) return;

    messagesContainer.appendChild(createMessageElement(text, 'user'));
    messageInput.value = '';
    updateInputState();
    scrollToBottom();
    showTypingIndicator();

    try {
        const response = await fetch('/api/send-text/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, session_id: sessionId })
        });

        const contentType = response.headers.get("content-type");
        if (!contentType || !contentType.includes("application/json")) {
            throw new Error("Server returned non-JSON response.");
        }

        const data = await response.json();
        removeTypingIndicator();

        if (!response.ok) throw new Error(data.error || "Server error");
        if (data.error) throw new Error(data.error);

        if (data.language) langIndicator.textContent = data.language.toUpperCase();

        messagesContainer.appendChild(createMessageElement(data.response_text, 'assistant', data.audio_url));
        scrollToBottom();

        // Autoplay assistant text reply IF audio URL exists
        if (data.audio_url) {
            const newlyAdded = messagesContainer.lastElementChild;
            const audioEl = newlyAdded.querySelector('audio');
            if (audioEl) audioEl.play().catch(e => console.log("Autoplay blocked"));
        }
    } catch (e) {
        removeTypingIndicator();
        messagesContainer.appendChild(createMessageElement('Error processing request. Check console.', 'assistant'));
        console.error("Chat Error:", e);
        scrollToBottom();
    }
}

async function sendVoiceMessageToServer(audioBlob) {
    showTypingIndicator();

    const formData = new FormData();
    formData.append('audio', audioBlob, 'record.webm');
    formData.append('session_id', sessionId);

    try {
        const response = await fetch('/api/send-voice/', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        removeTypingIndicator();

        if (data.error) throw new Error(data.error);

        // Optionally, append the transcribed text to the previously rendered User Audio Bubble
        if (data.language) langIndicator.textContent = data.language.toUpperCase();

        messagesContainer.appendChild(createMessageElement(data.response_text, 'assistant', data.audio_url));
        scrollToBottom();

        if (data.audio_url) {
            const newlyAdded = messagesContainer.lastElementChild;
            const audioEl = newlyAdded.querySelector('audio');
            if (audioEl) audioEl.play().catch(e => console.log("Autoplay blocked"));
        }
    } catch (e) {
        removeTypingIndicator();
        messagesContainer.appendChild(createMessageElement('Error processing voice request: ' + e.message, 'assistant'));
        scrollToBottom();
    }
}

// MediaRecorder Setup
async function setupRecorder() {
    if (!navigator.mediaDevices) return false;
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });

        mediaRecorder.ondataavailable = e => {
            if (e.data.size > 0) audioChunks.push(e.data);
        };

        mediaRecorder.onstop = () => {
            const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
            audioChunks = [];

            if (!isCanceled) {
                const blobUrl = URL.createObjectURL(audioBlob);
                let durationStr = formatTimer(recordingSeconds);

                // Optimistic Rendering
                const userMsg = createMessageElement(null, 'user', blobUrl);
                const durEl = userMsg.querySelector('.audio-duration-text');
                if (durEl) durEl.textContent = durationStr;

                messagesContainer.appendChild(userMsg);
                scrollToBottom();

                sendVoiceMessageToServer(audioBlob);
            }
        };
        return true;
    } catch (e) {
        console.error("Microphone access denied or error:", e);
        return false;
    }
}

async function startRecording() {
    if (!mediaRecorder) {
        const ready = await setupRecorder();
        if (!ready) return alert("Microphone access is required.");
    }

    audioChunks = [];
    isRecording = true;
    isCanceled = false;
    recordingSeconds = 0;
    recordingTimerEl.textContent = "0:00";

    mediaRecorder.start();

    recordingTimerInterval = setInterval(() => {
        recordingSeconds++;
        recordingTimerEl.textContent = formatTimer(recordingSeconds);
    }, 1000);

    // UI Toggles
    inputPill.classList.add('hidden-btn');
    recordingUI.classList.remove('hidden-btn');
    updateInputState();
}

function stopRecording(cancel = false) {
    if (!isRecording || !mediaRecorder) return;
    isRecording = false;
    isCanceled = cancel;

    clearInterval(recordingTimerInterval);
    mediaRecorder.stop();

    // UI Toggles
    recordingUI.classList.add('hidden-btn');
    inputPill.classList.remove('hidden-btn');
    updateInputState();
}

// Event Listeners
cancelRecordBtn.addEventListener('click', () => {
    stopRecording(true);
});

micBtn.addEventListener('click', () => {
    startRecording();
});

sendBtn.addEventListener('click', () => {
    if (isRecording) {
        stopRecording(false);
    } else {
        sendTextMessage(messageInput.value);
    }
});

messageInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        e.preventDefault();
        sendTextMessage(messageInput.value);
    }
});

// Setup on load
document.addEventListener('DOMContentLoaded', () => {
    scrollToBottom();
    const firstMsgTime = document.querySelector('.message.assistant .msg-time');
    if (firstMsgTime) firstMsgTime.textContent = getTimeString();
});
