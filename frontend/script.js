console.log("JavaScript loaded successfully!");
// ==========================================
// API CONFIGURATION
// ==========================================

const API_BASE = "http://127.0.0.1:8000";

// Unique session ID for this browser session
const sessionId = "web_" + Date.now();


// ==========================================
// CHAT FUNCTION
// ==========================================

async function sendMessage() {

    const messageInput = document.getElementById("messageInput");
    const message = messageInput.value.trim();

    const chatMessages = document.getElementById("chatMessages");
    const chatStatus = document.getElementById("chatStatus");
    const sendBtn = document.getElementById("sendBtn");

    if (!message) {
        chatStatus.textContent = "Please enter a message.";
        return;
    }

    // Display user message
    const userDiv = document.createElement("div");
    userDiv.className = "user-message";
    userDiv.textContent = message;

    chatMessages.appendChild(userDiv);

    messageInput.value = "";
    chatStatus.textContent = "Assistant is thinking...";
    sendBtn.disabled = true;

    try {

        const response = await fetch(`${API_BASE}/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message,
                session_id: sessionId
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to get a response.");
        }

        // Display assistant answer
        const assistantDiv = document.createElement("div");
        assistantDiv.className = "assistant-message";
        assistantDiv.textContent = data.answer;

        chatMessages.appendChild(assistantDiv);

        // Display sources
        if (data.sources && data.sources.length > 0) {

            const sourceDiv = document.createElement("div");
            sourceDiv.className = "sources";

            const heading = document.createElement("strong");
            heading.textContent = "Sources:";
            sourceDiv.appendChild(heading);

            const sourceList = document.createElement("ul");

            data.sources.forEach(source => {

                const item = document.createElement("li");

                item.textContent = source.page
                    ? `${source.file} - Page ${source.page}`
                    : source.file;

                sourceList.appendChild(item);
            });

            sourceDiv.appendChild(sourceList);
            chatMessages.appendChild(sourceDiv);
        }

        chatStatus.textContent = "Response received successfully.";

        chatMessages.scrollTop = chatMessages.scrollHeight;

    } catch (error) {

        chatStatus.textContent = "Error: " + error.message;

    } finally {

        sendBtn.disabled = false;
    }
}


// ==========================================
// DOCUMENT UPLOAD FUNCTION
// ==========================================

async function uploadDocument() {

    const fileInput = document.getElementById("fileInput");
    const uploadStatus = document.getElementById("uploadStatus");
    const uploadBtn = document.getElementById("uploadBtn");

    const file = fileInput.files[0];

    if (!file) {
        uploadStatus.textContent = "Please select a PDF or DOCX file.";
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    uploadBtn.disabled = true;
    uploadStatus.textContent = "Uploading document...";

    try {

        const response = await fetch(`${API_BASE}/documents`, {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Document upload failed.");
        }

        uploadStatus.textContent =
            data.message || "Document uploaded successfully.";

        fileInput.value = "";

    } catch (error) {

        uploadStatus.textContent = "Error: " + error.message;

    } finally {

        uploadBtn.disabled = false;
    }
}


// ==========================================
// EMAIL DRAFT FUNCTION
// ==========================================

async function draftEmail() {

    const tone = document.getElementById("tone").value;

    const emailSubject = document.getElementById("emailSubject");
    const emailBody = document.getElementById("emailBody");

    const emailStatus = document.getElementById("emailStatus");
    const draftBtn = document.getElementById("draftBtn");

    draftBtn.disabled = true;
    emailStatus.textContent = "Generating email draft...";

    try {

        const response = await fetch(`${API_BASE}/draft-email`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                session_id: sessionId,
                tone: tone
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Email draft generation failed.");
        }

        emailSubject.value = data.subject;
        emailBody.value = data.body;

        emailStatus.textContent =
            "Email draft generated successfully. You can edit it below.";

    } catch (error) {

        emailStatus.textContent = "Error: " + error.message;

    } finally {

        draftBtn.disabled = false;
    }
}


// ==========================================
// ENTER KEY TO SEND MESSAGE
// ==========================================

document.getElementById("messageInput").addEventListener("keydown", function(event) {

    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }

});
