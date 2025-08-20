import json
import os
import smtplib
import ssl
import threading
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import tkinter as tk
import re
from tkinter import scrolledtext, messagebox, filedialog, BooleanVar, Checkbutton
from ttkbootstrap import Style
from ttkbootstrap.constants import *
from ttkbootstrap import Frame, Label, Entry, Button, Text, Notebook
from PIL import Image, ImageTk
import ctypes

REMS_FILE = "config/remetentes.json"
DESTS_FILE = "config/destinatarios.json"
CONFIG_FILE = "config/config.json"


def load_json(filename, default):
    dir_path = os.path.dirname(filename)
    if dir_path and not os.path.exists(dir_path):
        os.makedirs(dir_path)
    if not os.path.exists(filename):
        with open(filename, "w") as f:
            json.dump(default, f, indent=4)
    with open(filename, "r") as f:
        return json.load(f)
    
def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

class CustomTitlebarApp:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Disparador de E-mails")
        self.window.iconbitmap("config/fg.ico")
        self.window.geometry("700x600+100+100")
        self.window.configure(bg="#222222")
        self.window.overrideredirect(True)  
        self.hwnd = ctypes.windll.user32.GetParent(self.window.winfo_id())


        self.style = Style("darkly")

        self.remetentes = load_json(REMS_FILE, [])
        self.destinatarios = load_json(DESTS_FILE, [])
        self.config_data = load_json(CONFIG_FILE, {"intervalo_envio": 10})

        self.create_titlebar()

        self.content = tk.Frame(self.window, bg="#222222")
        self.content.pack(side="top", fill="both", expand=True)

        self.notebook = Notebook(self.content)
        self.notebook.pack(fill="both", expand=True)

        self.create_aba_remetentes()
        self.create_aba_destinatarios()
        self.create_aba_mensagem()
        self.create_aba_console()
        self.create_aba_config()
        self.create_aba_disparo()

        self.window.protocol("WM_DELETE_WINDOW", self.window.quit)

    def create_titlebar(self):
        self.titlebar = tk.Frame(self.window, bg="#121212", height=30)
        self.titlebar.pack(side="top", fill="x")

        try:
            ico_img = Image.open("./config/fg.png").resize((20, 20), Image.Resampling.LANCZOS)
            self.ico = ImageTk.PhotoImage(ico_img)
            icon_label = tk.Label(self.titlebar, image=self.ico, bg="#121212")
            icon_label.pack(side="left", padx=(5, 2))
        except Exception as e:
            print(f"Falha ao carregar ícone: {e}")
            icon_label = None

        self.title_label = tk.Label(self.titlebar, text="Disparador de E-mails", fg="white", bg="#121212")
        self.title_label.pack(side="left", padx=5)

        btn_bg = "#121212"
        btn_fg = "white"
        btn_hover_bg = "#333333"

        def on_enter(e): e.widget['bg'] = btn_hover_bg
        def on_leave(e): e.widget['bg'] = btn_bg

        self.btn_close = tk.Label(self.titlebar, text="✕", bg=btn_bg, fg=btn_fg, width=4)
        self.btn_min = tk.Label(self.titlebar, text="🗕", bg=btn_bg, fg=btn_fg, width=4)
        self.btn_max = tk.Label(self.titlebar, text="🗖", bg=btn_bg, fg=btn_fg, width=4)

        self.btn_close.pack(side="right")
        self.btn_min.pack(side="right")
        self.btn_max.pack(side="right")

        for btn in [self.btn_close, self.btn_min, self.btn_max]:
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)

        self.btn_close.bind("<Button-1>", lambda e: self.window.quit())
        self.btn_min.bind("<Button-1>", lambda e: self.minimizar())
        self.btn_max.bind("<Button-1>", self.toggle_maximize)

        def start_move(event): self.x, self.y = event.x, event.y
        def stop_move(event): self.x = self.y = None
        def do_move(event):
            x = self.window.winfo_pointerx() - self.x
            y = self.window.winfo_pointery() - self.y
            self.window.geometry(f"+{x}+{y}")

        widgets = [self.titlebar, self.title_label]
        if icon_label:
            widgets.append(icon_label)
        for w in widgets:
            w.bind("<ButtonPress-1>", start_move)
            w.bind("<ButtonRelease-1>", stop_move)
            w.bind("<B1-Motion>", do_move)

    def minimizar(self):
        ctypes.windll.user32.ShowWindow(self.hwnd, 6)

    def toggle_maximize(self, event=None):
        if getattr(self, "is_maximized", False):
            self.window.geometry("700x600+100+100")
            self.is_maximized = False
        else:
            sw, sh = self.window.winfo_screenwidth(), self.window.winfo_screenheight()
            self.window.geometry(f"{sw}x{sh}+0+0")
            self.is_maximized = True

    def mainloop(self):
        self.window.mainloop()


    def create_aba_remetentes(self):
        frame = Frame(self.notebook)
        self.notebook.add(frame, text="Remetentes")

        Label(frame, text="E-mail do remetente:").pack(anchor="w", padx=20, pady=(10, 0))
        self.email_entry = Entry(frame, width=50)
        self.email_entry.pack(padx=20, pady=5)

        Label(frame, text="Senha de aplicativo (ex: Gmail):").pack(anchor="w", padx=20, pady=(10, 0))
        self.senha_entry = Entry(frame, width=50, show="*")
        self.senha_entry.pack(padx=20, pady=5)

        Button(frame, text="Adicionar Remetente", command=self.add_remetente).pack(pady=(10, 5))
        Button(frame, text="Remover Selecionado", command=self.remover_remetente).pack(pady=5)

        Label(frame, text="Remetentes Registrados:").pack(anchor="w", padx=20, pady=(15, 5))
        self.lista_remetentes = tk.Listbox(frame, height=10, width=60)
        self.lista_remetentes.pack(padx=20, pady=5)

        self.update_lista_remetentes()

    def add_remetente(self):
        email = self.email_entry.get().strip()
        senha = self.senha_entry.get().strip()
        if not email or not senha:
            messagebox.showerror("Erro", "Preencha email e senha.")
            return
        self.remetentes.append({"email": email, "senha": senha})
        save_json(REMS_FILE, self.remetentes)
        self.update_lista_remetentes()
        self.email_entry.delete(0, tk.END)
        self.senha_entry.delete(0, tk.END)

    def remover_remetente(self):
        sel = self.lista_remetentes.curselection()
        if sel:
            idx = sel[0]
            self.remetentes.pop(idx)
            save_json(REMS_FILE, self.remetentes)
            self.update_lista_remetentes()

    def update_lista_remetentes(self):
        self.lista_remetentes.delete(0, tk.END)
        for r in self.remetentes:
            self.lista_remetentes.insert(tk.END, r["email"])

    def create_aba_destinatarios(self):
        frame = Frame(self.notebook)
        self.notebook.add(frame, text="Destinatários")

        self.dest_entry = Entry(frame, width=50)
        self.dest_entry.pack(pady=10)
        self.dest_entry.insert(0, "Email do destinatário")

        Button(frame, text="Adicionar Destinatário", command=self.add_destinatario).pack(pady=5)
        Button(frame, text="Remover Selecionado", command=self.remover_destinatario).pack(pady=2)
        Button(frame, text="Importar de Arquivo (.txt)", command=self.importar_emails_txt).pack(pady=5)

        Label(frame, text="Destinatários Registrados:").pack(anchor="w", padx=20, pady=(15, 5))
        self.lista_dests = tk.Listbox(frame, height=10, width=60)
        self.lista_dests.pack(pady=10)

        self.update_lista_dests()

    def add_destinatario(self):
        email = self.dest_entry.get().strip()
        if email and email not in self.destinatarios:
            self.destinatarios.append(email)
            save_json(DESTS_FILE, self.destinatarios)
            self.update_lista_dests()
            self.dest_entry.delete(0, tk.END)

    def remover_destinatario(self):
        sel = self.lista_dests.curselection()
        if sel:
            idx = sel[0]
            self.destinatarios.pop(idx)
            save_json(DESTS_FILE, self.destinatarios)
            self.update_lista_dests()

    def importar_emails_txt(self):
        file_path = filedialog.askopenfilename(filetypes=[("Arquivos de Texto", "*.txt")])
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    for line in f:
                        email = line.strip()
                        if re.match(r"[^@]+@[^@]+\.[^@]+", email) and email not in self.destinatarios:
                            self.destinatarios.append(email)
                save_json(DESTS_FILE, self.destinatarios)
                self.update_lista_dests()
                messagebox.showinfo("Importado", "E-mails importados com sucesso.")
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao importar: {e}")

    def update_lista_dests(self):
        self.lista_dests.delete(0, tk.END)
        for d in self.destinatarios:
            self.lista_dests.insert(tk.END, d)

    def create_aba_mensagem(self):
        frame = Frame(self.notebook)
        self.notebook.add(frame, text="Mensagem")

        self.assunto_entry = Entry(frame, width=70)
        self.assunto_entry.pack(pady=10)
        self.assunto_entry.insert(0, "Assunto do E-mail")

        self.msg_text = Text(frame, width=80, height=20)
        self.msg_text.pack(pady=10)

        self.usar_html = BooleanVar()
        Checkbutton(frame, text="Mensagem em HTML", variable=self.usar_html).pack()

    def create_aba_console(self):
        frame = Frame(self.notebook)
        self.notebook.add(frame, text="Console")

        self.console = scrolledtext.ScrolledText(frame, width=80, height=25, state="disabled", bg="#222", fg="#0f0")
        self.console.pack(pady=10)

    def log(self, msg):
        self.console.config(state="normal")
        self.console.insert(tk.END, f"{msg}\n")
        self.console.see(tk.END)
        self.console.config(state="disabled")

    def create_aba_config(self):
        frame = Frame(self.notebook)
        self.notebook.add(frame, text="Configurações")

        Label(frame, text="Intervalo entre disparos (segundos):").pack(pady=10)
        self.intervalo_entry = Entry(frame, width=10)
        self.intervalo_entry.insert(0, str(self.config_data.get("intervalo_envio", 10)))
        self.intervalo_entry.pack()

        Button(frame, text="Salvar Configurações", command=self.salvar_config).pack(pady=10)

    def salvar_config(self):
        try:
            intervalo = int(self.intervalo_entry.get())
            self.config_data["intervalo_envio"] = intervalo
            save_json(CONFIG_FILE, self.config_data)
            messagebox.showinfo("Configurações", "Salvo com sucesso!")
        except:
            messagebox.showerror("Erro", "Valor inválido.")

    def create_aba_disparo(self):
        frame = Frame(self.notebook)
        self.notebook.add(frame, text="Disparo")

        btn_disparar = Button(frame, text="Disparar E-mails", bootstyle=SUCCESS, command=self.enviar_emails)
        btn_disparar.pack(pady=20)

    def enviar_emails(self):
        if not self.remetentes or not self.destinatarios:
            self.log("⚠️ Remetentes ou destinatários vazios.")
            return

        assunto = self.assunto_entry.get().strip()
        corpo = self.msg_text.get("1.0", tk.END).strip()
        enviar_com_html = self.usar_html.get()

        if not assunto or not corpo:
            self.log("⚠️ Assunto ou corpo da mensagem vazio.")
            return

        intervalo = self.config_data.get("intervalo_envio", 10)

        def worker():
            rem_index = 0
            for i, dest in enumerate(self.destinatarios):
                remetente = self.remetentes[rem_index]
                try:
                    msg = MIMEMultipart()
                    msg["From"] = remetente["email"]
                    msg["To"] = dest
                    msg["Subject"] = assunto

                    if enviar_com_html:
                        msg.attach(MIMEText(corpo, "html"))
                    else:
                        msg.attach(MIMEText(corpo, "plain"))

                    context = ssl.create_default_context()
                    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as smtp:
                        smtp.login(remetente["email"], remetente["senha"])
                        smtp.send_message(msg)

                    self.log(f"✅ Enviado para {dest} com {remetente['email']}")
                except Exception as e:
                    self.log(f"❌ Falha para {dest} com {remetente['email']} - {e}")
                rem_index = (rem_index + 1) % len(self.remetentes)
                time.sleep(intervalo)

        threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    app = CustomTitlebarApp()
    app.mainloop()