
const API_BASE_URL = "http://127.0.0.1:8000";

let apiKey = "";

const apiStatus = document.querySelector(".api-status");
const backendStatus = document.querySelector(".sidebar-footer");
const documentMessage = document.querySelector("#document-message");
const chatResponse = document.querySelector("#chat-response");
const documentList = document.querySelector("#document-list");
const searchInput = document.querySelector("#search-input");
const searchResults = document.querySelector("#search-results");

function setMessage(element, message) {
    element.textContent = message;
}

async function apiRequest(endpoint, options = {}) {
    if (!apiKey) {
        throw new Error("Enter your API key before using the application.");
    }

    const headers = new Headers(options.headers || {});
    headers.set("X-API-Key", apiKey);

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.detail || `Request failed (${response.status})`);
    }

    return data;
}

async function checkBackend() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);

        if (!response.ok) {
            throw new Error("Backend unavailable");
        }

        const data = await response.json();

        document.querySelector("#system-status").textContent =
            data.status === "healthy" ? "Healthy" : "Unknown";

        backendStatus.lastChild.textContent = " Backend connected";
        backendStatus.querySelector(".status-indicator").style.background =
            "#22c58b";
    } catch {
        document.querySelector("#system-status").textContent = "Offline";
        backendStatus.lastChild.textContent = " Backend disconnected";
    }
}

async function loadDashboardStats() {
    try {
        const stats = await apiRequest("/dashboard/stats");

        document.querySelector("#document-count").textContent =
            stats.documents;

        document.querySelector("#chunk-count").textContent =
            stats.indexed_chunks;

        document.querySelector("#system-status").textContent =
            stats.database_status === "connected"
                ? "Healthy"
                : "Database offline";

    } catch (error) {
        document.querySelector("#system-status").textContent =
            "Unavailable";

        console.error("Dashboard statistics error:", error.message);
    }
}

async function loadDocuments() {
    try {
        setMessage(documentList, "Loading stored documents...");

        const result = await apiRequest("/documents/");

        documentList.replaceChildren();

        if (!result.documents || result.documents.length === 0) {
            setMessage(documentList, "No documents have been uploaded yet.");
            return;
        }

        result.documents.forEach((doc) => {
            const card = document.createElement("article");
            card.className = "document-item";

            const header = document.createElement("div");
            header.className = "document-item-header";

            const filename = document.createElement("h4");
            filename.textContent = doc.filename;

            const status = document.createElement("span");
            status.className = `document-status ${doc.indexing_status}`;
            status.textContent =
                doc.indexing_status === "indexed" ? "Indexed" : "Pending";

            header.append(filename, status);

            const metadata = document.createElement("p");
            metadata.className = "document-item-meta";
            metadata.textContent =
                `Pages: ${doc.page_count ?? "N/A"} | ` +
                `Chunks: ${doc.chunk_count} | ` +
                `Indexed: ${doc.indexed_chunks} | ` +
                `Size: ${(doc.file_size / 1024).toFixed(1)} KB`;

            const date = document.createElement("p");
            date.className = "document-item-meta";
            date.textContent = doc.created_at
                ? `Uploaded: ${new Date(doc.created_at).toLocaleString()}`
                : "Upload date unavailable";

            card.append(header, metadata, date);
            documentList.appendChild(card);
        });

    } catch (error) {
        setMessage(documentList, `Could not load documents: ${error.message}`);
    }
}

async function configureApiKey() {
    const keyInput = document.querySelector("#api-key-input");

    apiKey = keyInput.value.trim();

    if (!apiKey) {
        apiStatus.textContent = "API key not configured";
        return;
    }

    await testApiConnection();
}

async function testApiConnection() {
    try {
        apiStatus.textContent = "Validating API key...";

        const result = await apiRequest("/auth/check");

        if (result.authenticated) {
            apiStatus.textContent = "API authenticated successfully";
            await loadDashboardStats();
            await loadDocuments();
        } else {
            apiStatus.textContent = "Authentication failed";
        }

    } catch (error) {
        apiStatus.textContent = `Connection failed: ${error.message}`;
    }
}

async function uploadDocument() {
    const fileInput = document.querySelector("#document-file");
    const file = fileInput.files[0];

    if (!file) {
        setMessage(documentMessage, "Select a document first.");
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
        setMessage(documentMessage, "Uploading document...");

        const result = await apiRequest("/documents/upload", {
            method: "POST",
            body: formData
        });

        setMessage(
            documentMessage,
            `${result.message}. Document ID: ${result.document_id}. Chunks: ${result.chunks_created}.`
        );

        fileInput.value = "";

        await loadDocuments();
        await loadDashboardStats();

    } catch (error) {
        setMessage(documentMessage, error.message);
    }
}

async function generateEmbeddings() {
    try {
        setMessage(documentMessage, "Generating local embeddings...");

        const result = await apiRequest("/embeddings/generate", {
            method: "POST"
        });

        setMessage(
            documentMessage,
            `Embeddings generated. Chunks processed: ${result.chunks_processed}. Model: ${result.model}.`
        );

        await loadDocuments();
        await loadDashboardStats();
        
    } catch (error) {
        setMessage(documentMessage, error.message);
    }
}

async function searchDocuments() {
    const query = searchInput.value.trim();

    if (!query) {
        setMessage(searchResults, "Enter a search query first.");
        return;
    }

    try {
        setMessage(searchResults, "Searching your documents...");

        const result = await apiRequest("/search/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                query: query,
                limit: 5,
                min_similarity: 0.0
            })
        });

        searchResults.replaceChildren();

        const resultsHeading = document.createElement("h3");

        resultsHeading.textContent =
            `${result.results_count} results found for: "${result.query}"`;

        searchResults.appendChild(resultsHeading);

        if (!result.results || result.results.length === 0) {
            const emptyMessage = document.createElement("p");
            emptyMessage.textContent = "No matching results found.";
            searchResults.appendChild(emptyMessage);
            return;
        }

        result.results.forEach((item) => {
            const card = document.createElement("article");
            card.className = "search-result";

            const title = document.createElement("h3");
            title.textContent = item.filename || "Unknown document";

            const content = document.createElement("p");
            content.textContent = item.content;

            const metadata = document.createElement("div");
            metadata.className = "search-result-meta";

            metadata.textContent =
                `Similarity: ${(item.similarity * 100).toFixed(2)}% | ` +
                `Document ID: ${item.document_id} | ` +
                `Chunk: ${item.chunk_index}`;

            card.append(title, content, metadata);
            searchResults.appendChild(card);
        });

    } catch (error) {
        setMessage(searchResults, error.message);
    }
}


async function askAssistant() {
    const questionInput = document.querySelector("#question-input");
    const question = questionInput.value.trim();

    if (!question) {
        setMessage(chatResponse, "Enter a question first.");
        return;
    }

    try {
        setMessage(chatResponse, "Searching documents and generating answer...");

        const result = await apiRequest("/chat/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: question,
                min_similarity: 0.30
            })
        });

        chatResponse.replaceChildren();

        const answer = document.createElement("p");
        answer.textContent = result.answer;
        chatResponse.appendChild(answer);

        const status = document.createElement("p");
        status.textContent = result.supported
            ? "Answer supported by retrieved documents."
            : "The documents do not provide sufficient evidence.";
        chatResponse.appendChild(status);

        if (result.sources && result.sources.length > 0) {
            const heading = document.createElement("h4");
            heading.textContent = "Sources";
            chatResponse.appendChild(heading);

            result.sources.forEach((source) => {
                const item = document.createElement("p");
                item.textContent =
                    `${source.filename} | Chunk: ${source.chunk_index} | ` +
                    `Similarity: ${(source.similarity * 100).toFixed(2)}%`;

                chatResponse.appendChild(item);
            });
        }

    } catch (error) {
        setMessage(chatResponse, `Chat error: ${error.message}`);
    }
}

document.querySelector("#upload-button")
    .addEventListener("click", uploadDocument);

document.querySelector("#embeddings-button")
    .addEventListener("click", generateEmbeddings);

document.querySelector("#chat-button")
    .addEventListener("click", askAssistant);

document.querySelector("#search-button")
    .addEventListener("click", searchDocuments);

document.querySelector("#api-key-button")
    .addEventListener("click", configureApiKey);

checkBackend();
