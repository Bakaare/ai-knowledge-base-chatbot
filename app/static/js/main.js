const menuButton = document.querySelector("[data-menu-button]");
const sidebar = document.querySelector("[data-sidebar]");

if (menuButton && sidebar) {
    menuButton.addEventListener("click", () => {
        sidebar.classList.toggle("is-open");
        document.body.classList.toggle("has-sidebar-open");
    });
}

document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("submit", () => {
        form.classList.add("is-loading");

        form.querySelectorAll("button[type='submit'], [data-loading-target]").forEach((element) => {
            element.setAttribute("aria-busy", "true");
            element.classList.add("is-loading");
        });
    });
});

document.querySelectorAll("[data-loading-link]").forEach((link) => {
    link.addEventListener("click", () => {
        link.classList.add("is-loading");
        link.setAttribute("aria-busy", "true");
    });
});

const uploadForm = document.querySelector("[data-upload-form]");
const dropZone = document.querySelector("[data-drop-zone]");
const fileInput = document.querySelector("[data-file-input]");
const fileLabel = document.querySelector("[data-file-label]");
const progressShell = document.querySelector("[data-progress-shell]");
const progressBar = document.querySelector("[data-progress-bar]");
const uploadMessage = document.querySelector("[data-upload-message]");

function showMessage(target, message, type) {
    if (!target) {
        return;
    }

    target.textContent = message;
    target.className = `upload-message is-${type}`;
}

function setSelectedFile(file) {
    if (fileInput && file) {
        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);
        fileInput.files = dataTransfer.files;
    }

    if (fileLabel && file) {
        fileLabel.textContent = file.name;
    }
}

if (dropZone && fileInput) {
    ["dragenter", "dragover"].forEach((eventName) => {
        dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropZone.classList.add("is-dragging");
        });
    });

    ["dragleave", "drop"].forEach((eventName) => {
        dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropZone.classList.remove("is-dragging");
        });
    });

    dropZone.addEventListener("drop", (event) => {
        const [file] = event.dataTransfer.files;
        setSelectedFile(file);
    });

    fileInput.addEventListener("change", () => {
        const [file] = fileInput.files;
        if (fileLabel && file) {
            fileLabel.textContent = file.name;
        }
    });
}

if (uploadForm && fileInput) {
    uploadForm.addEventListener("submit", (event) => {
        event.preventDefault();

        const [file] = fileInput.files;
        if (!file) {
            showMessage(uploadMessage, "Please choose a PDF document before uploading.", "error");
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        const request = new XMLHttpRequest();
        uploadForm.classList.add("is-loading");
        showMessage(uploadMessage, "Uploading document...", "info");

        if (progressShell && progressBar) {
            progressShell.setAttribute("aria-hidden", "false");
            progressBar.style.width = "0%";
        }

        request.upload.addEventListener("progress", (event) => {
            if (event.lengthComputable && progressBar) {
                const progress = Math.round((event.loaded / event.total) * 100);
                progressBar.style.width = `${progress}%`;
            }
        });

        request.addEventListener("load", () => {
            uploadForm.classList.remove("is-loading");

            let payload = {};
            try {
                payload = JSON.parse(request.responseText);
            } catch {
                payload = { message: "Upload failed. Please try again." };
            }

            if (request.status >= 200 && request.status < 300 && payload.success) {
                if (progressBar) {
                    progressBar.style.width = "100%";
                }
                showMessage(uploadMessage, payload.message || "Document uploaded successfully.", "success");
                window.setTimeout(() => {
                    window.location.href = "/documents";
                }, 900);
                return;
            }

            showMessage(uploadMessage, payload.message || "Upload failed. Please check the file and try again.", "error");
        });

        request.addEventListener("error", () => {
            uploadForm.classList.remove("is-loading");
            showMessage(uploadMessage, "Network error while uploading. Please try again.", "error");
        });

        request.open("POST", "/api/documents/upload");
        request.send(formData);
    });
}

document.querySelectorAll("[data-delete-document]").forEach((button) => {
    button.addEventListener("click", async () => {
        const documentId = button.getAttribute("data-delete-document");
        const messageTarget = document.querySelector("[data-documents-message]");

        button.disabled = true;
        button.classList.add("is-loading");

        try {
            const response = await fetch(`/api/documents/${documentId}`, {
                method: "DELETE",
                headers: { "Accept": "application/json" },
            });
            const payload = await response.json();

            if (!response.ok || !payload.success) {
                showMessage(messageTarget, payload.message || "Unable to delete document.", "error");
                button.disabled = false;
                button.classList.remove("is-loading");
                return;
            }

            const row = document.querySelector(`[data-document-row="${documentId}"]`);
            if (row) {
                row.remove();
            }
            showMessage(messageTarget, payload.message || "Document deleted successfully.", "success");
        } catch {
            showMessage(messageTarget, "Network error while deleting. Please try again.", "error");
            button.disabled = false;
            button.classList.remove("is-loading");
        }
    });
});

document.querySelectorAll("[data-reprocess-document]").forEach((button) => {
    button.addEventListener("click", async () => {
        const documentId = button.getAttribute("data-reprocess-document");
        const messageTarget = document.querySelector("[data-documents-message]");

        button.disabled = true;
        button.classList.add("is-loading");
        showMessage(messageTarget, "Reprocessing document...", "info");

        try {
            const response = await fetch(`/api/documents/${documentId}/reprocess`, {
                method: "POST",
                headers: { "Accept": "application/json" },
            });
            const payload = await response.json();

            if (!response.ok || !payload.success) {
                showMessage(messageTarget, payload.message || "Unable to reprocess document.", "error");
                button.disabled = false;
                button.classList.remove("is-loading");
                return;
            }

            showMessage(messageTarget, payload.message || "Document reprocessed successfully.", "success");
            window.setTimeout(() => {
                window.location.reload();
            }, 900);
        } catch {
            showMessage(messageTarget, "Network error while reprocessing. Please try again.", "error");
            button.disabled = false;
            button.classList.remove("is-loading");
        }
    });
});

const chatForm = document.querySelector("[data-chat-form]");
const chatStream = document.querySelector("[data-chat-stream]");
const citationList = document.querySelector("[data-citation-list]");
const searchForm = document.querySelector("[data-search-form]");
const searchResults = document.querySelector("[data-search-results]");

function escapeHtml(value) {
    return value
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function renderMarkdown(value) {
    const escaped = escapeHtml(value);
    return escaped
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\n/g, "<br>");
}

function appendChatMessage(role, content, isLoading = false) {
    if (!chatStream) {
        return null;
    }

    const wrapper = document.createElement("div");
    wrapper.className = role === "user" ? "user-message" : "assistant-message";
    wrapper.innerHTML = `
        <div class="message-avatar">${role === "user" ? "You" : "AI"}</div>
        <div class="message-bubble ${isLoading ? "typing" : ""}">
            ${isLoading ? "<span></span><span></span><span></span>" : renderMarkdown(content)}
        </div>
    `;
    chatStream.appendChild(wrapper);
    chatStream.scrollTop = chatStream.scrollHeight;
    return wrapper;
}

function renderCitations(citations) {
    if (!citationList) {
        return;
    }

    if (!citations.length) {
        citationList.innerHTML = '<p class="muted-copy">No citations were returned.</p>';
        return;
    }

    citationList.innerHTML = citations.map((citation, index) => `
        <a class="citation-card" href="/api/documents/${citation.document_id}" target="_blank" rel="noreferrer">
            <strong>${index + 1}. ${escapeHtml(citation.document_title)}</strong>
            <span>Page ${citation.page_number} · Score ${Number(citation.score).toFixed(3)}</span>
            <p>${escapeHtml(citation.snippet)}</p>
        </a>
    `).join("");
}

if (chatForm) {
    chatForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const input = chatForm.querySelector("input[name='question']");
        const question = input.value.trim();

        if (question.length < 3) {
            return;
        }

        appendChatMessage("user", question);
        input.value = "";
        chatForm.classList.add("is-loading");
        const loadingMessage = appendChatMessage("assistant", "", true);

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ question, top_k: 5 }),
            });
            const payload = await response.json();

            if (!response.ok || !payload.success) {
                loadingMessage.remove();
                appendChatMessage("assistant", payload.message || "I could not answer that question right now.");
                renderCitations([]);
                return;
            }

            loadingMessage.querySelector(".message-bubble").classList.remove("typing");
            loadingMessage.querySelector(".message-bubble").innerHTML = renderMarkdown(payload.data.answer);
            renderCitations(payload.data.citations || []);
        } catch {
            if (loadingMessage) {
                loadingMessage.remove();
            }
            appendChatMessage("assistant", "Network error while contacting the AI service. Please try again.");
        } finally {
            chatForm.classList.remove("is-loading");
            chatStream.scrollTop = chatStream.scrollHeight;
        }
    });
}

if (searchForm) {
    searchForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const input = searchForm.querySelector("input[name='query']");
        const query = input.value.trim();

        if (query.length < 3) {
            return;
        }

        searchForm.classList.add("is-loading");
        searchResults.innerHTML = '<p class="muted-copy">Searching...</p>';

        try {
            const response = await fetch("/api/search", {
                method: "POST",
                headers: {
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ query, top_k: 5 }),
            });
            const payload = await response.json();

            if (!response.ok || !payload.success) {
                searchResults.innerHTML = `<p class="muted-copy">${escapeHtml(payload.message || "Search failed.")}</p>`;
                return;
            }

            const results = payload.data.results || [];
            if (!results.length) {
                searchResults.innerHTML = '<p class="muted-copy">No relevant chunks found.</p>';
                return;
            }

            searchResults.innerHTML = results.map((result, index) => `
                <a class="citation-card" href="/api/documents/${result.document_id}" target="_blank" rel="noreferrer">
                    <strong>${index + 1}. ${escapeHtml(result.document_title)}</strong>
                    <span>Page ${result.page_number} · Score ${Number(result.score).toFixed(3)}</span>
                    <p>${escapeHtml(result.snippet)}</p>
                </a>
            `).join("");
        } catch {
            searchResults.innerHTML = '<p class="muted-copy">Network error while searching.</p>';
        } finally {
            searchForm.classList.remove("is-loading");
        }
    });
}

const clearChatHistoryButton = document.querySelector("[data-clear-chat-history]");

if (clearChatHistoryButton) {
    clearChatHistoryButton.addEventListener("click", async () => {
        const messageTarget = document.querySelector("[data-history-message]");
        clearChatHistoryButton.disabled = true;

        try {
            const response = await fetch("/api/chat/history", {
                method: "DELETE",
                headers: { "Accept": "application/json" },
            });
            const payload = await response.json();
            showMessage(messageTarget, payload.message || "History deleted.", response.ok ? "success" : "error");
            if (response.ok) {
                window.setTimeout(() => window.location.reload(), 700);
            }
        } catch {
            showMessage(messageTarget, "Unable to delete chat history.", "error");
            clearChatHistoryButton.disabled = false;
        }
    });
}
