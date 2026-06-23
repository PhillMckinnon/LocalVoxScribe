import asyncio

import customtkinter as ctk
import os
import threading
import json
from shared.db_manager import save_prompt, get_user_prompts, init_db, delete_prompt
from shared.rabbitmq_utils import publish_message
from threads import ResultListener
from tkinter import messagebox


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        init_db()

        self.title("AI Media Processor")
        self.geometry("600x500")

        self.label = ctk.CTkLabel(self, text="Select Processing Prompt", font=("Arial", 16, "bold"))
        self.label.pack(pady=10)

        self.prompts = ["Summary", "Action Items"]
        db_prompts = get_user_prompts("admin")  # Using 'admin' as default local user
        self.prompts.extend([p[0] for p in db_prompts])

        self.prompt_cb = ctk.CTkComboBox(self, values=self.prompts, width=300)
        self.prompt_cb.pack(pady=5)

        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.pack(pady=10)

        self.new_btn = ctk.CTkButton(self.btn_frame, text="Create New Prompt", command=self.create_prompt)
        self.new_btn.grid(row=0, column=0, padx=5)

        self.upload_btn = ctk.CTkButton(self.btn_frame, text="Upload File", fg_color="green", command=self.upload_file)
        self.upload_btn.grid(row=0, column=1, padx=5)

        self.del_btn = ctk.CTkButton(self.btn_frame, text="Delete Selected", fg_color="red", command=self.remove_prompt)
        self.del_btn.grid(row=0, column=2, padx=5)

        self.result_text = ctk.CTkTextbox(self, width=550, height=250)
        self.result_text.pack(pady=20)

        self.listener = ResultListener(self.on_result_received)
        self.listener.start()

    def on_result_received(self, body):
        self.result_text.delete("0.0", "end")

        if isinstance(body, bytes):
            body = body.decode("utf-8")

        body_str = str(body).strip()

        if body_str.startswith("{") and body_str.endswith("}"):
            try:
                data = json.loads(body_str)
                chat_id = data.get("chat_id")
                user_id = data.get("user_id")

                if chat_id == "desktop_session" and user_id == "admin":
                    clean_text = data.get("summary") or data.get("result") or "No content found."
                    self.result_text.insert("0.0", clean_text)
                    return
            except Exception as json_err:
                self.result_text.insert("0.0", f"JSON Parse Error: {json_err}\n\nRaw Data:\n{body_str}")
                return

        self.result_text.insert("0.0", body_str)

    def remove_prompt(self):
        target = self.prompt_cb.get()
        if target in ["Summary", "Action Items"]:
            return

        delete_prompt("admin", target)

        new_prompts = ["Summary", "Action Items"]
        db_prompts = get_user_prompts("admin")
        new_prompts.extend([p[0] for p in db_prompts])
        self.prompt_cb.configure(values=new_prompts)
        self.prompt_cb.set("Summary")


    def create_prompt(self):
        try:
            name_dialog = ctk.CTkInputDialog(text="Enter a name for this prompt:", title="Prompt Name")
            name = name_dialog.get_input()
            if name:
                name = name.strip()
                if name in ["Summary", "Action Items"]:
                    messagebox.showwarning(title="Can't override default", message="Error, default name detected!")
            if name:
                content_dialog = ctk.CTkInputDialog(text=f"Enter instructions for '{name}':", title="Prompt Content")
                content = content_dialog.get_input()

                if content:
                    save_prompt("admin", name, content)
                    current_vals = list(self.prompt_cb.cget("values"))
                    current_vals.append(name)
                    self.prompt_cb.configure(values=current_vals)
                    self.prompt_cb.set(name)
        except Exception as e:
            print(e)



    def upload_file(self):
        file_path = ctk.filedialog.askopenfilename()
        if file_path:


            selected_name = self.prompt_cb.get()

            prompt_mapping = {
                "Summary": "Summarize the following transcript concisely:",
                "Action Items": "Extract a bulleted list of action items and deadlines from this transcript:"
            }

            if selected_name in prompt_mapping:
                final_prompt = prompt_mapping.get(selected_name, selected_name)
            else:
                from shared.db_manager import get_prompt_content
                user_id = "admin"
                final_prompt = get_prompt_content(user_id, selected_name)

            dest = f"/app/storage/raw_media/{os.path.basename(file_path)}"
            try:
                import shutil
                shutil.copy(file_path, dest)
            except Exception as e:
                self.result_text.insert("0.0", f"❌ File Error: {e}\n")
                return

            task = {
                "user_id": "admin",
                "chat_id": "desktop_session",
                "file_path": dest,
                "custom_prompt": final_prompt
            }

            threading.Thread(target=lambda: publish_message("media_tasks", task)).start()


if __name__ == "__main__":
    app = App()
    app.mainloop()