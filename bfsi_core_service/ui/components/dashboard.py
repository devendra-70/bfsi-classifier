import gradio as gr

def render_super_admin_tab():
    gr.Markdown("### 🌍 Global Super Admin Telemetry")
    jwt_input = gr.Textbox(label="Super Admin JWT", type="password")
    btn = gr.Button("Connect Global Stream", variant="primary")

    with gr.Row():
        box1 = gr.HTML("<div style='padding:20px; background:#1e293b; border-radius:8px; text-align:center;'><h3>Total System Traffic</h3><h1 id='super-total'>--</h1></div>")
        box2 = gr.HTML("<div style='padding:20px; background:#064e3b; border-radius:8px; text-align:center;'><h3>Successfully Routed</h3><h1 id='super-routed'>--</h1></div>")
        box3 = gr.HTML("<div style='padding:20px; background:#7f1d1d; border-radius:8px; text-align:center;'><h3>Pending AI Engine</h3><h1 id='super-unrouted'>--</h1></div>")

    js = """
    function(token) {
        if (window.superSource) window.superSource.close();
        window.superSource = new EventSource('http://127.0.0.1:8000/api/v1/admin/super-stream?token=' + token);
        window.superSource.onmessage = e => {
            const d = JSON.parse(e.data);
            document.getElementById('super-total').innerText = d.total;
            document.getElementById('super-routed').innerText = d.routed;
            document.getElementById('super-unrouted').innerText = d.unrouted;
        };
        window.superSource.onerror = () => document.getElementById('super-total').innerText = "ERR";
    }
    """
    btn.click(fn=None, inputs=[jwt_input], js=js)


def render_dept_admin_tab():
    gr.Markdown("### 🏢 Department Admin Queue (Team Siloed)")
    jwt_input = gr.Textbox(label="Department Admin JWT", type="password")
    btn = gr.Button("Connect Department Stream", variant="primary")

    with gr.Row():
        box1 = gr.HTML("<div style='padding:20px; background:#1e293b; border-radius:8px; text-align:center;'><h3>Total Assigned to Team</h3><h1 id='dept-total'>--</h1></div>")
        box2 = gr.HTML("<div style='padding:20px; background:#b45309; border-radius:8px; text-align:center;'><h3>Needs Human Review</h3><h1 id='dept-review'>--</h1></div>")
        box3 = gr.HTML("<div style='padding:20px; background:#991b1b; border-radius:8px; text-align:center;'><h3>High Priority Alerts</h3><h1 id='dept-high'>--</h1></div>")

    js = """
    function(token) {
        if (window.deptSource) window.deptSource.close();
        window.deptSource = new EventSource('http://127.0.0.1:8000/api/v1/admin/dept-stream?token=' + token);
        window.deptSource.onmessage = e => {
            const d = JSON.parse(e.data);
            document.getElementById('dept-total').innerText = d.team_total;
            document.getElementById('dept-review').innerText = d.needs_review;
            document.getElementById('dept-high').innerText = d.high_priority;
        };
        window.deptSource.onerror = () => document.getElementById('dept-total').innerText = "ERR";
    }
    """
    btn.click(fn=None, inputs=[jwt_input], js=js)