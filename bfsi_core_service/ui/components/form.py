import gradio as gr
import requests

# Hardcoded for native local setup to avoid IPv6/IPv4 mismatches
API_URL = "http://127.0.0.1:8000/api/v1/complaints/"


def submit_complaint(customer_id, name, email, channel, account_type, complaint_text, token):
    """
    Acts as a pure client to the REST API.
    Passes the JWT token in the Authorization header.
    """
    if not token:
        return "Error: You must be logged in (provide a JWT token)."

    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "customer_id": customer_id,
        "customer_name": name,
        "customer_email": email or None,
        "channel": channel,
        "account_type": account_type,
        "complaint_text": complaint_text
    }

    try:
        response = requests.post(API_URL, json=payload, headers=headers)

        # FIXED: Check if the response is actually JSON before parsing
        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError:
            return f"❌ CRASH (Status {response.status_code}): The backend crashed and did not return JSON. Check your Uvicorn terminal logs for the Traceback!"

        if response.status_code == 200:
            prefix = "⚠️ DUPLICATE DETECTED:\n" if data.get("is_duplicate") else "✅ SUCCESS:\n"
            return f"{prefix}{data.get('message')}\nComplaint ID: {data.get('complaint_id')}\nStatus: {data.get('status')}"
        elif response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "unknown time")
            return f"⏳ RATE LIMITED: {data.get('detail')} (Try again in {retry_after} seconds)"
        else:
            return f"❌ ERROR {response.status_code}: {data.get('detail')}"

    except requests.exceptions.ConnectionError:
        return "❌ SYSTEM ERROR: Cannot connect to the core API service."

def render_form_tab():
    """Renders the standard user submission interface."""
    gr.Markdown("### 📝 Submit a New Complaint")

    with gr.Row():
        mock_jwt = gr.Textbox(label="Mock JWT Bearer Token (For Testing)", type="password")
        cust_id = gr.Textbox(label="Customer ID (Must match JWT)", placeholder="e.g., CUST-9921")

    with gr.Row():
        name = gr.Textbox(label="Full Name")
        email = gr.Textbox(label="Email Address (Optional)")

    with gr.Row():
        channel = gr.Dropdown(choices=["web", "mobile_app", "branch"], label="Submission Channel")
        account_type = gr.Dropdown(choices=["savings", "checking", "credit_card", "loan"], label="Account Type")

    complaint_text = gr.Textbox(
        label="Complaint Details",
        lines=5,
        placeholder="Please describe your issue in detail (minimum 20 characters)..."
    )

    submit_btn = gr.Button("Submit Complaint", variant="primary")
    output_console = gr.Textbox(label="System Response", interactive=False, lines=4)

    submit_btn.click(
        fn=submit_complaint,
        inputs=[cust_id, name, email, channel, account_type, complaint_text, mock_jwt],
        outputs=output_console
    )