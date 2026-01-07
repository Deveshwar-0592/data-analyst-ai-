// main.js
let myChart = null;
let currentArtifactData = null;
let liveModeInterval = null;

const elements = {
    history: document.getElementById("chat-history"),
    input: document.getElementById("prompt"),
    submit: document.getElementById("submit"),
    panel: document.getElementById("artifact-panel"),
    content: document.getElementById("artifact-content"),
    title: document.getElementById("artifact-title"),
    closeBtn: document.getElementById("close-artifact"),
    themeBtn: document.getElementById("theme-toggle"),
    liveBox: document.getElementById("live-mode"),
    dlPng: document.getElementById("download-png"),
    dlCsv: document.getElementById("download-csv")
};

function addMessage(text, sender, isThinking = false) {
    const div = document.createElement("div");
    div.className = `message ${sender}-message`;
    
    if (isThinking) {
        div.id = "thinking-msg";
        div.innerHTML = `<div class="thinking-bubble"><div class="spinner"></div> Thinking...</div>`;
    } else {
        let formatted = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
        div.innerHTML = formatted;
    }

    elements.history.appendChild(div);
    elements.history.scrollTop = elements.history.scrollHeight;
}

function addArtifactCard(type, data, chartConfig = null) {
    const div = document.createElement("div");
    div.className = "message ai-message artifact-card-container";

    let icon = type === 'chart' ? '📊' : '📄';
    let title = type === 'chart' ? 'Visual Analysis' : 'Data Table';

    div.innerHTML = `
        <div class="artifact-card">
            <div class="artifact-icon">${icon}</div>
            <div class="artifact-info">
                <span class="artifact-title">${title}</span>
                <span class="artifact-desc">Click to view</span>
            </div>
            <div class="artifact-arrow">→</div>
        </div>
    `;

    div.querySelector(".artifact-card").addEventListener("click", () => {
        if (type === 'chart') renderChart(chartConfig);
        else renderTable(data);
    });

    elements.history.appendChild(div);
    elements.history.scrollTop = elements.history.scrollHeight;
}

function renderTable(data) {
    if (!Array.isArray(data) || data.length === 0) {
        alert("No data");
        return;
    }

    currentArtifactData = { type: 'csv', data };
    elements.content.innerHTML = "";
    elements.title.textContent = "Data";

    const wrapper = document.createElement("div");
    wrapper.className = "table-wrapper";
    const table = document.createElement("table");

    const headers = Object.keys(data[0]);
    const thead = document.createElement("thead");
    const trH = document.createElement("tr");
    headers.forEach(h => {
        const th = document.createElement("th");
        th.textContent = h;
        trH.appendChild(th);
    });
    thead.appendChild(trH);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    data.forEach(row => {
        const tr = document.createElement("tr");
        headers.forEach(h => {
            const td = document.createElement("td");
            td.textContent = row[h] ?? "-";
            tr.appendChild(td);
        });
        tbody.appendChild(tr);
    });
    table.appendChild(tbody);

    wrapper.appendChild(table);
    elements.content.appendChild(wrapper);
    elements.panel.classList.remove("hidden");
}

function renderChart(config) {
    if (!config) return;
    currentArtifactData = { type: 'png' };
    elements.content.innerHTML = "";
    elements.title.textContent = "Visualization";

    const container = document.createElement("div");
    container.className = "chart-container";
    const canvas = document.createElement("canvas");
    container.appendChild(canvas);
    elements.content.appendChild(container);

    if (myChart) myChart.destroy();
    try {
        myChart = new Chart(canvas.getContext('2d'), config);
    } catch (e) {
        alert("Chart error");
    }
    elements.panel.classList.remove("hidden");
}

async function sendPrompt() {
    const text = elements.input.value.trim();
    if (!text) return;
    elements.input.value = "";
    elements.submit.disabled = true;

    addMessage(text, 'user');
    addMessage("", 'ai', true);

    try {
        const r = await fetch("/api/prompt", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({ prompt: text })
        });

        const result = await r.json();
        document.getElementById("thinking-msg")?.remove();

        if (result.message) addMessage(result.message, 'ai');
        if (result.error) addMessage(result.error, 'ai');

        if (result.chart) addArtifactCard('chart', null, result.chart);
        if (result.data) addArtifactCard('table', result.data);

    } catch (e) {
        document.getElementById("thinking-msg")?.remove();
        addMessage(e.message, 'ai');
    } finally {
        elements.submit.disabled = false;
        elements.input.focus();
    }
}

elements.submit.addEventListener("click", sendPrompt);

elements.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendPrompt();
    }
});

elements.closeBtn.addEventListener("click", () => {
    elements.panel.classList.add("hidden");
});

elements.themeBtn.addEventListener("click", () => {
    const body = document.body;
    const light = body.getAttribute("data-theme") === "light";
    body.setAttribute("data-theme", light ? "dark" : "light");
    elements.themeBtn.textContent = light ? "🌙" : "☀️";
});

elements.dlCsv.addEventListener("click", () => {
    if (currentArtifactData?.type !== 'csv') return alert("No data");
    const rows = currentArtifactData.data;
    const headers = Object.keys(rows[0]);
    const csv = [
        headers.join(','),
        ...rows.map(r => headers.map(h => JSON.stringify(r[h] ?? "")).join(','))
    ].join('\n');
    const blob = new Blob([csv], {type: "text/csv"});
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "export.csv";
    a.click();
});

elements.dlPng.addEventListener("click", () => {
    if (!myChart) return alert("No chart");
    const a = document.createElement("a");
    a.href = myChart.toBase64Image();
    a.download = "chart.png";
    a.click();
});
