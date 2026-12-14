// Hermes' native launch page disallows framing. Use its ticket exchange and
// tab storage format, scoped to the current Supervisor Ingress path.
async function request(path, method, headers) {
    const response = await fetch(path, { method, headers, redirect: "error" });
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
}

// nginx can be ready before the dashboard during a cold start.
async function getTicket() {
    for (let attempt = 0; ; attempt++) {
        try {
            return await request("./ha-ticket", "POST", { "X-HA-Launch": "1" });
        } catch (error) {
            if (attempt >= 10 || !["502", "503", "504"].includes(error.message)) throw error;
            await new Promise(resolve => setTimeout(resolve, 1500));
        }
    }
}

async function launch() {
    const { ticket } = await getTicket();
    if (!ticket) throw new Error("Missing ticket");
    const { token } = await request("./ha-session", "GET", { "X-Hermes-Window-Ticket": ticket });
    if (!token) throw new Error("Missing session");
    const base = new URL("./", location.href);
    const key = JSON.stringify([base.origin, base.pathname.slice(0, -1)]);
    sessionStorage.setItem("hermes.webapp.session.v1:" + key, token);
    location.replace(base.href);
}

launch().catch(() => {
    document.getElementById("status").textContent =
        "Hermes could not open a session. Check the app log and allow tab storage, then retry.";
    const retry = document.querySelector("button");
    retry.hidden = false;
    retry.onclick = () => location.reload();
});
