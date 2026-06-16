import gradio as gr
from fastapi import FastAPI
from ui.components.form import render_form_tab
from ui.components.dashboard import render_super_admin_tab, render_dept_admin_tab


def mount_gradio_app(app: FastAPI) -> FastAPI:
    with gr.Blocks(theme=gr.themes.Monochrome()) as ui:
        gr.Markdown("# 🏦 BFSI Complaints Management System")

        with gr.Tabs():
            with gr.Tab("Submit Complaint"):
                render_form_tab()

            with gr.Tab("Department Admin"):
                render_dept_admin_tab()

            with gr.Tab("Super Admin"):
                render_super_admin_tab()

    return gr.mount_gradio_app(app, ui, path="/")