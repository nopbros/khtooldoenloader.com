import customtkinter as ctk
import threading
import subprocess
from datetime import datetime
import random
import string
import os
from PIL import Image
import csv
import tkinter as tk
import json
import requests

from utils import (
    generate_password,
    generate_email,
    parse_proxy,
    save_settings,
    load_settings,
    save_account_to_csv,
    get_faker_locale,
    PASSWORD_CHARS,
)

# Application Theme and Color Settings
ctk.set_appearance_mode("dark")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

# Custom Color Palette based on requirements
BG_COLOR = "#0B0E14"       # Deep futuristic space background
CARD_COLOR = "#151923"     # Slightly elevated card surface
BORDER_COLOR = "#2A3143"   # Glassmorphism edge reflection
PRIMARY_COLOR = "#3B82F6"  # Vibrant SaaS Blue
PRIMARY_HOVER = "#2563EB"  
SECONDARY_COLOR = "#8B5CF6"
ACCENT_COLOR = "#0EA5E9"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#64748B"     # Professional muted tone for labels
SUCCESS_COLOR = "#10B981"  # Emerald Green
WARNING_COLOR = "#F59E0B"  # Amber Orange

class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip_window = None
        self.id = None
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.widget.bind("<ButtonPress>", self.leave) # Hide on click

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.hide()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(400, self.show) # 400ms delay

    def unschedule(self):
        id_ = self.id
        self.id = None
        if id_:
            self.widget.after_cancel(id_)

    def show(self):
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.tooltip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.attributes("-topmost", True)
        tw.attributes("-alpha", 0.0) # Start fully transparent
        
        label = tk.Label(tw, text=self.text, background=CARD_COLOR, foreground=TEXT_MAIN, 
                         relief="solid", borderwidth=1, font=("Arial", 9))
        label.pack(ipadx=8, ipady=4)
        self.fade_in()

    def fade_in(self, alpha=0.0):
        if self.tooltip_window:
            alpha += 0.1
            try:
                self.tooltip_window.attributes("-alpha", alpha)
                if alpha < 1.0:
                    self.tooltip_window.after(20, lambda: self.fade_in(alpha))
            except tk.TclError:
                pass # The window was closed before the fade finished

    def hide(self):
        tw = self.tooltip_window
        self.tooltip_window = None
        if tw:
            try:
                current_alpha = float(tw.attributes("-alpha"))
                self.fade_out(tw, current_alpha)
            except tk.TclError:
                tw.destroy()

    def fade_out(self, tw, alpha):
        alpha -= 0.1
        try:
            if alpha > 0.0:
                tw.attributes("-alpha", alpha)
                tw.after(20, lambda: self.fade_out(tw, alpha))
            else:
                tw.destroy()
        except tk.TclError:
            pass

class SocialMediaManagerUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window configuration
        self.title("Social Media Account Manager Tool")
        self.geometry("1400x850")
        self.configure(fg_color=BG_COLOR)
        self.minsize(1200, 700)

        # Configure Grid Layout
        self.grid_rowconfigure(1, weight=1) # Main dashboard area grows
        self.grid_columnconfigure(0, weight=1)

        # Build UI Sections
        self.nav_buttons = {}
        self.frames = {}
        self.build_top_navigation()
        self.build_content_container()
        self.select_tab("Dashboard")
        self.load_settings()

    def build_top_navigation(self):
        nav_frame = ctk.CTkFrame(self, fg_color=CARD_COLOR, corner_radius=0, height=70, border_width=1, border_color=BORDER_COLOR)
        nav_frame.grid(row=0, column=0, sticky="ew")
        nav_frame.grid_columnconfigure(7, weight=1) # Spacer to push settings to the right

        # App Logo / Title
        logo_label = ctk.CTkLabel(nav_frame, text="⚡ AccountSaaS", font=ctk.CTkFont(size=22, weight="bold"), text_color=TEXT_MAIN)
        logo_label.grid(row=0, column=0, padx=24, pady=15)

        # Nav Buttons
        nav_items = ["Dashboard", "Account Creator", "Proxy Manager", "Verification", "Settings"]
        for i, item in enumerate(nav_items):
            btn = ctk.CTkButton(nav_frame, text=item, fg_color="transparent", text_color=TEXT_MUTED, 
                                hover_color=BORDER_COLOR, corner_radius=8, font=ctk.CTkFont(size=14, weight="bold"),
                                command=lambda name=item: self.select_tab(name))
            btn.grid(row=0, column=i+1, padx=8, pady=15)
            self.nav_buttons[item] = btn

        # Right Side Nav
        self.theme_switch = ctk.CTkSwitch(nav_frame, text="Dark Mode", command=self.toggle_theme, font=ctk.CTkFont(weight="bold", size=13),
                                          progress_color=PRIMARY_COLOR, button_color=TEXT_MAIN)
        self.theme_switch.select()
        self.theme_switch.grid(row=0, column=8, padx=20)
        
        profile_btn = ctk.CTkButton(nav_frame, text="User Profile", fg_color=PRIMARY_COLOR, hover_color=PRIMARY_HOVER, text_color=TEXT_MAIN, font=ctk.CTkFont(weight="bold"), corner_radius=8, command=self.open_user_profile)
        profile_btn.grid(row=0, column=9, padx=20, pady=15)

    def select_tab(self, tab_name):
        # Update button styles
        for name, btn in self.nav_buttons.items():
            if name == tab_name:
                btn.configure(text_color=TEXT_MAIN, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR)
            else:
                btn.configure(text_color=TEXT_MUTED, fg_color="transparent", border_width=0)
        
        # Show selected frame
        for name, frame in self.frames.items():
            if name == tab_name:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()

    def build_content_container(self):
        self.content_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, sticky="nsew")
        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)

        # 1. Build Dashboard Tab
        self.frames["Dashboard"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.frames["Dashboard"].grid_rowconfigure(0, weight=1)
        self.frames["Dashboard"].grid_columnconfigure(0, weight=1)
        
        self.dash_main = ctk.CTkFrame(self.frames["Dashboard"], fg_color="transparent")
        self.dash_main.grid(row=0, column=0, sticky="nsew", padx=20, pady=(20, 0))
        self.dash_main.grid_columnconfigure((0, 1, 2), weight=1, uniform="col")
        self.dash_main.grid_rowconfigure(0, weight=1)

        self.build_left_panel(self.dash_main)
        self.build_center_panel(self.dash_main)
        self.build_right_panel(self.dash_main)
        self.build_bottom_statistics(self.frames["Dashboard"])
        self.build_log_panel(self.frames["Dashboard"])

        # 2. Build Placeholders for Other Tabs
        for tab in ["Account Creator", "Proxy Manager", "Verification"]:
            f = ctk.CTkFrame(self.content_frame, fg_color="transparent")
            lbl = ctk.CTkLabel(f, text=f"{tab} Workspace", font=ctk.CTkFont(size=24, weight="bold"), text_color=TEXT_MUTED)
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            self.frames[tab] = f
            
        # 3. Build Settings Tab
        self.build_settings_tab()

    def build_settings_tab(self):
        settings_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.frames["Settings"] = settings_frame
        
        panel = ctk.CTkFrame(settings_frame, fg_color=CARD_COLOR, corner_radius=16, border_width=1, border_color=BORDER_COLOR)
        panel.pack(fill="both", expand=True, padx=40, pady=40)
        
        title = ctk.CTkLabel(panel, text="Application Settings", font=ctk.CTkFont(size=24, weight="bold"), text_color=TEXT_MAIN)
        title.pack(pady=(30, 20), padx=30, anchor="w")
        
        # Text Inputs
        ctk.CTkLabel(panel, text="Default Export Path", font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(10, 5))
        self.path_entry = ctk.CTkEntry(panel, width=500, height=38, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR, placeholder_text="C:/Users/Admin/Exports...")
        self.path_entry.pack(anchor="w", padx=30, pady=(0, 20))
        
        ctk.CTkLabel(panel, text="LDPlayer Console Path", font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(10, 5))
        self.ld_entry = ctk.CTkEntry(panel, width=500, height=38, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR, placeholder_text="C:/LDPlayer/LDPlayer9/ldconsole.exe")
        self.ld_entry.pack(anchor="w", padx=30, pady=(0, 20))
        
        ctk.CTkLabel(panel, text="Max Threads", font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(10, 5))
        self.threads_entry = ctk.CTkEntry(panel, width=200, height=38, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR, placeholder_text="10")
        self.threads_entry.pack(anchor="w", padx=30, pady=(0, 20))
        
        # Toggle Switches
        ctk.CTkLabel(panel, text="Preferences", font=ctk.CTkFont(size=16, weight="bold"), text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(20, 10))
        
        self.settings_switches = {}
        switches = ["Enable Auto-Save", "Play Notification Sounds", "Use Hardware Acceleration"]
        for i, text in enumerate(switches):
            switch = ctk.CTkSwitch(panel, text=text, font=ctk.CTkFont(size=13, weight="bold"), progress_color=PRIMARY_COLOR)
            if i != 1: switch.select() # Select 1st and 3rd by default
            switch.pack(anchor="w", padx=30, pady=10)
            self.settings_switches[text] = switch
        
        save_btn = ctk.CTkButton(panel, text="Save Settings", font=ctk.CTkFont(weight="bold"), fg_color=PRIMARY_COLOR, hover_color=PRIMARY_HOVER, height=40, command=self.save_settings)
        save_btn.pack(anchor="w", padx=30, pady=40)

    def save_settings(self):
        config = {
            "export_path": self.path_entry.get(),
            "ldplayer_path": self.ld_entry.get(),
            "max_threads": self.threads_entry.get(),
            "auto_save": self.settings_switches["Enable Auto-Save"].get(),
            "sounds": self.settings_switches["Play Notification Sounds"].get(),
            "hw_accel": self.settings_switches["Use Hardware Acceleration"].get()
        }
        try:
            with open("config.json", "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4)
            self.log("Settings saved successfully!")
        except Exception as e:
            self.log(f"Error saving settings: {e}")

    def load_settings(self):
        if not os.path.exists("config.json"):
            return
            
        try:
            with open("config.json", "r", encoding="utf-8") as f:
                config = json.load(f)
                
            if config.get("export_path"):
                self.path_entry.delete(0, "end")
                self.path_entry.insert(0, config["export_path"])
            if config.get("ldplayer_path"):
                self.ld_entry.delete(0, "end")
                self.ld_entry.insert(0, config["ldplayer_path"])
            if config.get("max_threads"):
                self.threads_entry.delete(0, "end")
                self.threads_entry.insert(0, config["max_threads"])
                
            for text in ["Enable Auto-Save", "Play Notification Sounds", "Use Hardware Acceleration"]:
                key = "auto_save" if "Auto-Save" in text else ("sounds" if "Sounds" in text else "hw_accel")
                if text in self.settings_switches and key in config:
                    if config[key] == 1: self.settings_switches[text].select()
                    else: self.settings_switches[text].deselect()
        except Exception as e:
            self.log(f"Error loading settings: {e}")

    def build_left_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=CARD_COLOR, corner_radius=16, border_width=1, border_color=BORDER_COLOR)
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        title = ctk.CTkLabel(panel, text="Account Creation", font=ctk.CTkFont(size=20, weight="bold"), text_color=TEXT_MAIN)
        title.pack(pady=(24, 16), padx=24, anchor="w")

        # Inputs
        self.engine_dropdown = self._create_dropdown(panel, "Automation Engine", ["Chrome Browser", "LDPlayer Emulator"])
        self.platform_dropdown = self._create_dropdown(panel, "Platform Selection", ["Facebook", "TikTok", "Instagram", "X (Twitter)"])
        self.country_dropdown = self._create_dropdown(panel, "Country Selector", ["United States", "United Kingdom", "Canada", "Germany"])
        self.gender_dropdown = self._create_dropdown(panel, "Gender", ["Random", "Male", "Female"])

        # Account Details Output
        ctk.CTkLabel(panel, text="Account Details", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=24, pady=(5, 2))
        
        self.name_entry = ctk.CTkEntry(panel, placeholder_text="Generated Name", height=34, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR)
        self.name_entry.pack(fill="x", padx=24, pady=(0, 6))
        
        self.pass_entry = ctk.CTkEntry(panel, placeholder_text="Generated Password", height=34, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR)
        self.pass_entry.pack(fill="x", padx=24, pady=(0, 6))
        
        self.email_entry = ctk.CTkEntry(panel, placeholder_text="Fetched Email", height=34, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR)
        self.email_entry.pack(fill="x", padx=24, pady=(0, 10))

        # Generation Controls
        gen_frame = ctk.CTkFrame(panel, fg_color="transparent")
        gen_frame.pack(fill="x", padx=24, pady=5)
        gen_frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="col")
        
        ctk.CTkButton(gen_frame, text="Name", fg_color=SUCCESS_COLOR, hover_color="#059669", text_color="white", corner_radius=6, height=32, command=self.generate_random_name).grid(row=0, column=0, padx=2, sticky="ew")
        ctk.CTkButton(gen_frame, text="Password", fg_color=WARNING_COLOR, hover_color="#D97706", text_color="white", corner_radius=6, height=32, command=self.generate_random_password).grid(row=0, column=1, padx=2, sticky="ew")
        ctk.CTkButton(gen_frame, text="Email", fg_color=SECONDARY_COLOR, hover_color="#7C3AED", text_color="white", corner_radius=6, height=32, command=self.fetch_random_email).grid(row=0, column=2, padx=2, sticky="ew")

        # Load custom PNG icon safely
        try:
            self.btn_icon = ctk.CTkImage(light_image=Image.open("icon.png"), dark_image=Image.open("icon.png"), size=(20, 20))
            btn_text = " Start"
        except FileNotFoundError:
            self.btn_icon = None
            btn_text = "🚀 Start"

        # Open CSV Action
        self.open_csv_btn = ctk.CTkButton(panel, text="📂 Open Accounts CSV", fg_color=BG_COLOR, hover_color=BORDER_COLOR, border_width=1, border_color=BORDER_COLOR, text_color=TEXT_MAIN, height=36, corner_radius=8, font=ctk.CTkFont(weight="bold"), command=self.open_csv_file)
        self.open_csv_btn.pack(side="bottom", fill="x", padx=24, pady=(0, 24))

        # Primary Action
        self.register_btn = ctk.CTkButton(panel, text=btn_text, image=self.btn_icon, fg_color=SUCCESS_COLOR, hover_color="#059669", height=44, corner_radius=8, font=ctk.CTkFont(size=15, weight="bold"), command=self.start_account_creation)
        self.register_btn.pack(side="bottom", fill="x", padx=24, pady=(10, 10))

    def build_center_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=CARD_COLOR, corner_radius=16, border_width=1, border_color=BORDER_COLOR)
        panel.grid(row=0, column=1, sticky="nsew", padx=10)

        title = ctk.CTkLabel(panel, text="Verification Center", font=ctk.CTkFont(size=20, weight="bold"), text_color=TEXT_MAIN)
        title.pack(pady=(24, 16), padx=24, anchor="w")

        self._create_dropdown(panel, "SMS Provider", ["SMSActivate", "5SIM", "Twilio", "TextVerify"])
        
        # API Key
        ctk.CTkLabel(panel, text="API Key", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=24, pady=(5, 2))
        ctk.CTkEntry(panel, placeholder_text="Enter Provider API Key...", show="*", height=38, border_width=1, border_color=BORDER_COLOR, fg_color=BG_COLOR).pack(fill="x", padx=24, pady=(0, 20))

        # OTP Queue (Scrollable)
        ctk.CTkLabel(panel, text="Verification Queue", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=24, pady=(10, 5))
        self.queue_frame = ctk.CTkScrollableFrame(panel, fg_color=BG_COLOR, corner_radius=12, height=150, border_width=1, border_color=BORDER_COLOR)
        self.queue_frame.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        # Dummy Data for queue
        for i in range(5):
            lbl = ctk.CTkLabel(self.queue_frame, text=f"Task #{1042+i} - Waiting for SMS...", text_color=TEXT_MUTED, font=ctk.CTkFont(size=12))
            lbl.pack(anchor="w", pady=2)

    def build_right_panel(self, parent):
        self.right_panel = ctk.CTkFrame(parent, fg_color=CARD_COLOR, corner_radius=16, border_width=1, border_color=BORDER_COLOR)
        self.right_panel.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        panel = self.right_panel

        title = ctk.CTkLabel(panel, text="Proxy Manager", font=ctk.CTkFont(size=20, weight="bold"), text_color=TEXT_MAIN)
        title.pack(pady=(24, 16), padx=24, anchor="w")

        self._create_dropdown(panel, "Proxy Protocol", ["HTTP/HTTPS", "SOCKS5", "OpenVPN", "Residential"])

        # Proxy Input
        ctk.CTkLabel(panel, text="Proxy List (ip:port:user:pass)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=24, pady=(5, 2))
        ctk.CTkTextbox(panel, height=110, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR, corner_radius=8).pack(fill="x", padx=24, pady=(0, 20))

        # Action Buttons
        ctk.CTkButton(panel, text="Test Proxies", fg_color=ACCENT_COLOR, hover_color="#0284C7", height=38, corner_radius=8, font=ctk.CTkFont(weight="bold"), text_color="white").pack(fill="x", padx=24, pady=5)
        
        # Status Box
        status_frame = ctk.CTkFrame(panel, fg_color=BG_COLOR, corner_radius=12, border_width=1, border_color=BORDER_COLOR)
        status_frame.pack(fill="both", expand=True, padx=24, pady=24)
        ctk.CTkLabel(status_frame, text="Proxy Health", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 5))
        
        # Fake Progress Bar for health
        ctk.CTkLabel(status_frame, text="Active & Healthy: 85%", text_color=ACCENT_COLOR).pack()
        bar = ctk.CTkProgressBar(status_frame, progress_color=ACCENT_COLOR)
        bar.pack(padx=20, pady=10)
        bar.set(0.85)

    def build_bottom_statistics(self, parent):
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent", height=100)
        stats_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))
        
        stats_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="col")

        stats = [
            ("Total Accounts", "0", PRIMARY_COLOR),
            ("Successful", "0", "#10B981"), # Green
            ("Failed", "0", "#EF4444"), # Red
            ("Active Proxies", "0", SECONDARY_COLOR),
            ("Today's Progress", "0%", ACCENT_COLOR)
        ]

        for i, (title, value, color) in enumerate(stats):
            card = ctk.CTkFrame(stats_frame, fg_color=CARD_COLOR, corner_radius=16, border_width=1, border_color=BORDER_COLOR)
            card.grid(row=0, column=i, sticky="nsew", padx=5)
            
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_MUTED).pack(pady=(18, 0))
            ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=32, weight="bold"), text_color=color).pack(pady=(2, 18))

    def build_log_panel(self, parent):
        log_container = ctk.CTkFrame(parent, fg_color=CARD_COLOR, corner_radius=16, border_width=1, border_color=BORDER_COLOR)
        log_container.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 20))
        
        header_frame = ctk.CTkFrame(log_container, fg_color="transparent")
        header_frame.pack(fill="x", padx=24, pady=(15, 5))
        
        ctk.CTkLabel(header_frame, text="Activity Logs", font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_MAIN).pack(side="left")
        ctk.CTkButton(header_frame, text="Clear", width=60, height=24, fg_color=BG_COLOR, hover_color=BORDER_COLOR, border_width=1, border_color=BORDER_COLOR, text_color=TEXT_MAIN, font=ctk.CTkFont(size=11), command=self.clear_logs).pack(side="right")
        
        self.log_textbox = ctk.CTkTextbox(log_container, height=120, fg_color=BG_COLOR, border_width=1, border_color=BORDER_COLOR, corner_radius=8, font=ctk.CTkFont(size=12), text_color=TEXT_MUTED)
        self.log_textbox.pack(fill="x", expand=True, padx=24, pady=(0, 20))
        self.log_textbox.configure(state="disabled")

    def clear_logs(self):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

    def log(self, message):
        print(message)  # Keep writing to standard console as well
        def update_ui():
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.log_textbox.configure(state="normal")
            self.log_textbox.insert("end", f"[{timestamp}] {message}\n")
            self.log_textbox.see("end")  # Auto-scroll to the bottom
            self.log_textbox.configure(state="disabled")
        self.after(0, update_ui)  # Thread-safe UI update

    def reset_register_button(self):
        def update_btn():
            text = " Start" if self.btn_icon else "🚀 Start"
            self.register_btn.configure(state="normal", text=text, image=self.btn_icon, fg_color=SUCCESS_COLOR, hover_color="#059669")
        self.after(0, update_btn)  # Thread-safe UI update

    def clear_verification_queue(self):
        for widget in self.queue_frame.winfo_children():
            widget.destroy()

    def start_proxy_test(self):
        # Run in a background thread to prevent UI freezing
        threading.Thread(target=self.run_proxy_test, daemon=True).start()
        
    def run_proxy_test(self):
        raw_proxies = self.proxy_textbox.get("1.0", "end-1c").strip().split('\n')
        proxies_to_test = [p.strip() for p in raw_proxies if p.strip()]
        
        total = len(proxies_to_test)
        if total == 0:
            self.log("No proxies to test. Please enter proxies.")
            return
            
        self.log(f"Testing {total} proxies...")
        working = 0
        valid_proxies = []
        protocol = self.proxy_protocol_dropdown.get()
        prefix = "socks5" if protocol == "SOCKS5" else "http"
        
        for i, proxy_line in enumerate(proxies_to_test):
            parts = proxy_line.split(':')
            
            if len(parts) == 4:
                ip, port, user, pw = parts
                proxy_url = f"{prefix}://{user}:{pw}@{ip}:{port}"
            elif len(parts) == 2:
                ip, port = parts
                proxy_url = f"{prefix}://{ip}:{port}"
            else:
                self.log(f"Invalid proxy format: {proxy_line}")
                continue
                
            proxy_dict = {"http": proxy_url, "https": proxy_url}
            
            try:
                # Ping a reliable endpoint with a 5-second timeout
                res = requests.get("https://httpbin.org/ip", proxies=proxy_dict, timeout=5)
                if res.status_code == 200:
                    working += 1
                    valid_proxies.append(proxy_line)
                    self.log(f"Proxy OK: {proxy_line}")
                else:
                    self.log(f"Proxy Failed (HTTP {res.status_code}): {proxy_line}")
            except requests.exceptions.ProxyError:
                self.log(f"Proxy Error (Connection Refused/Auth Failed): {proxy_line}")
            except requests.exceptions.ConnectTimeout:
                self.log(f"Proxy Timeout (Too slow): {proxy_line}")
            except requests.exceptions.RequestException as e:
                self.log(f"Proxy Failed ({type(e).__name__}): {proxy_line}")
            except Exception as e:
                self.log(f"Proxy Failed (Unknown Error): {proxy_line}")
            
            # Calculate progress and update UI safely
            progress = (i + 1) / total
            health_pct = int((working / total) * 100)
            self.after(0, lambda prog=progress, pct=health_pct: [self.proxy_health_bar.set(prog), self.proxy_health_label.configure(text=f"Active & Healthy: {pct}%")])
            
        self.log(f"Proxy test complete. {working}/{total} are working.")
        
        # Safely update the UI textbox from the background thread
        def update_textbox():
            self.proxy_textbox.delete("1.0", "end")
            if valid_proxies:
                self.proxy_textbox.insert("1.0", "\n".join(valid_proxies) + "\n")
        self.after(0, update_textbox)

        if valid_proxies:
            try:
                with open("working_proxies.txt", "w", encoding="utf-8") as f:
                    for p in valid_proxies:
                        f.write(f"{p}\n")
                self.log(f"Successfully saved working proxies to working_proxies.txt")
            except Exception as e:
                self.log(f"Failed to save working proxies: {e}")

    def open_user_profile(self):
        profile_window = ctk.CTkToplevel(self)
        profile_window.title("User Profile")
        profile_window.geometry("400x500")
        profile_window.configure(fg_color=BG_COLOR)
        profile_window.transient(self) # Keep on top of main window
        profile_window.grab_set() # Make it modal
        
        title = ctk.CTkLabel(profile_window, text="User Profile", font=ctk.CTkFont(size=24, weight="bold"), text_color=TEXT_MAIN)
        title.pack(pady=(40, 20))
        
        ctk.CTkLabel(profile_window, text="Username: Administrator", font=ctk.CTkFont(size=15)).pack(pady=8)
        ctk.CTkLabel(profile_window, text="Email: admin@accountsaas.com", font=ctk.CTkFont(size=15)).pack(pady=8)
        ctk.CTkLabel(profile_window, text="License Plan: Enterprise (Active)", font=ctk.CTkFont(size=15), text_color=ACCENT_COLOR).pack(pady=8)
        
        close_btn = ctk.CTkButton(profile_window, text="Close", command=profile_window.destroy, fg_color=CARD_COLOR, hover_color=BORDER_COLOR, border_width=1, border_color=BORDER_COLOR, text_color=TEXT_MAIN)
        close_btn.pack(pady=40)

    def generate_random_name(self):
        try:
            from faker import Faker
        except ImportError:
            self.log("Faker is not installed! Run: pip install faker")
            return

        selected_country = self.country_dropdown.get()
        selected_gender = self.gender_dropdown.get()
        locales = {
            "United States": "en_US",
            "United Kingdom": "en_GB",
            "Canada": "en_CA",
            "Germany": "de_DE"
        }
        
        fake = Faker(locales.get(selected_country, "en_US"))
        
        if selected_gender == "Male":
            name = fake.name_male()
        elif selected_gender == "Female":
            name = fake.name_female()
        else:
            name = fake.name()
        
        self.name_entry.delete(0, 'end')
        self.name_entry.insert(0, name)
        self.log(f"Generated Name ({selected_country}, {selected_gender}): {name}")

    def generate_random_password(self):
        characters = string.ascii_letters + string.digits + "!@#$%^&*"
        password = "".join(random.choices(characters, k=14))
        
        self.pass_entry.delete(0, 'end')
        self.pass_entry.insert(0, password)
        self.log(f"Generated Password: {password}")

    def fetch_random_email(self):
        domains = ["@tempmail.com", "@inbox.lv", "@proton.me", "@catchall.net"]
        # Generate a realistic looking email prefix based on the generated name if available
        if self.name_entry.get():
            prefix = self.name_entry.get().replace(" ", ".").lower() + str(random.randint(10, 999))
        else:
            prefix = "".join(random.choices(string.ascii_lowercase, k=8))
            
        email = f"{prefix}{random.choice(domains)}"
        self.email_entry.delete(0, 'end')
        self.email_entry.insert(0, email)
        self.log(f"Fetched Temporary Email: {email}")

    def start_account_creation(self):
        engine = self.engine_dropdown.get()
        platform = self.platform_dropdown.get()
        self.log(f"Initializing automation sequence for {platform} using {engine}...")
        
        # Disable button to prevent spam-clicking
        self.register_btn.configure(state="disabled", text="⏳ Starting...", image=None, fg_color=TEXT_MUTED)
        
        # Clear the verification queue for the new run
        self.clear_verification_queue()
        
        # Start master automation loop
        threading.Thread(target=self.automation_loop_thread, daemon=True).start()

    def automation_loop_thread(self):
        import time
        try:
            run_count = int(self.run_count_entry.get())
        except ValueError:
            run_count = 1
            
        engine = self.engine_dropdown.get()
        
        # Parse proxies for rotation
        raw_proxies = self.proxy_textbox.get("1.0", "end-1c").strip().split('\n')
        proxies = [p.strip() for p in raw_proxies if p.strip()]
        
        for i in range(run_count):
            self.log(f"\n=== Starting Account Creation {i+1} of {run_count} ===")
            
            # Generate new data for this specific run
            self.after(0, self.generate_random_name)
            self.after(0, self.generate_random_password)
            self.after(0, self.fetch_random_email)
            time.sleep(1.5) # Wait briefly for UI textboxes to populate
            
            # Rotate IP/Proxy
            current_proxy = proxies[i % len(proxies)] if proxies else None
            
            if engine == "Chrome Browser":
                self.run_chrome_automation(current_proxy)
            elif engine == "LDPlayer Emulator":
                self.run_ldplayer_automation(current_proxy)
                
            if i < run_count - 1:
                self.log("Waiting 3 seconds before starting the next account...")
                time.sleep(3)
                
        self.log("\n✅ All account creation tasks completed!")
        self.reset_register_button()

    def run_chrome_automation(self, proxy_str=None):
        try:
            from playwright.sync_api import sync_playwright
            import time
            
            self.log("Launching Chrome via Playwright...")
            with sync_playwright() as p:
                launch_args = {"headless": False}
                
                # Apply Proxy IP Change
                if proxy_str:
                    self.log(f"🔄 Applying Proxy IP: {proxy_str}")
                    protocol = self.proxy_protocol_dropdown.get()
                    prefix = "socks5" if protocol == "SOCKS5" else "http"
                    parts = proxy_str.split(':')
                    if len(parts) == 4:
                        launch_args["proxy"] = {"server": f"{prefix}://{parts[0]}:{parts[1]}", "username": parts[2], "password": parts[3]}
                    elif len(parts) == 2:
                        launch_args["proxy"] = {"server": f"{prefix}://{parts[0]}:{parts[1]}"}

                browser = p.chromium.launch(**launch_args)
                page = browser.new_page()
                
                page.goto("https://www.google.com")
                time.sleep(5) # This is where your automation script will go
                
                self.save_account_to_csv()

                browser.close()
            self.log("Chrome automation finished.")
        except ImportError:
            self.log("Playwright is not installed! Run: pip install playwright && playwright install chromium")
            self.update_account_stats(success=False)
        except Exception as e:
            self.log(f"Chrome Automation Error: {e}")
            self.update_account_stats(success=False)

    def run_ldplayer_automation(self, proxy_str=None):
        try:
            import time
            ldconsole_path = self.ld_entry.get()
            if not ldconsole_path:
                ldconsole_path = r"C:\LDPlayer\LDPlayer9\ldconsole.exe" # Fallback path
            
            self.log(f"Launching LDPlayer via {ldconsole_path}...")
            
            # 1. Command to launch emulator index 0
            subprocess.run([ldconsole_path, "launch", "--index", "0"], check=True)
            
            # 2. Wait for Android to boot up
            time.sleep(15) 
            
            self.save_account_to_csv()

            self.log("LDPlayer successfully launched.")
            
            self.log(f"Closing Instance 0 to reset state for next run...")
            subprocess.run([ldconsole_path, "quit", "--index", "0"            {
              "semi": true,
              "trailingComma": "es5",
              "singleQuote": false,
              "printWidth": 100,
              "tabWidth": 4,
              "useTabs": false
            }], check=True)
            time.sleep(5)
        except Exception as e:
            self.log(f"LDPlayer Automation Error: {e}")
            self.update_account_stats(success=False)

    def save_account_to_csv(self):
        name = self.name_entry.get()
        password = self.pass_entry.get()
        email = self.email_entry.get()
        platform = self.platform_dropdown.get()
        
        if not any([name, password, email]):
            self.update_account_stats(success=False)
            return
            
        filepath = "accounts.csv"
        file_exists = os.path.isfile(filepath)
        
        try:
            with open(filepath, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["Date", "Platform", "Name", "Email", "Password"])
                writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), platform, name, email, password])
            self.log(f"Account saved to {filepath}")
            self.update_account_stats(success=True)
        except Exception as e:
            self.log(f"Failed to save CSV: {e}")
            self.update_account_stats(success=False)

    def open_csv_file(self):
        filepath = "accounts.csv"
        if os.path.exists(filepath):
            try:
                if os.name == 'nt':  # For Windows
                    os.startfile(filepath)
                else:  # For macOS and Linux fallback
                    import sys
                    opener = "open" if sys.platform == "darwin" else "xdg-open"
                    subprocess.call([opener, filepath])
                self.log(f"Opened {filepath}")
            except Exception as e:
                self.log(f"Failed to open CSV: {e}")
        else:
            self.log(f"File '{filepath}' does not exist yet. Create an account first!")

    def _create_dropdown(self, parent, label_text, options):
        """Helper to keep layout clean"""
        ctk.CTkLabel(parent, text=label_text, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=24, pady=(5, 2))
        dropdown = ctk.CTkOptionMenu(parent, values=options, height=38, fg_color=BG_COLOR, button_color=BG_COLOR, button_hover_color=BORDER_COLOR, text_color=TEXT_MAIN, dropdown_fg_color=CARD_COLOR, dropdown_hover_color=BORDER_COLOR, dropdown_text_color=TEXT_MAIN)
        dropdown.pack(fill="x", padx=24, pady=(0, 16))
        return dropdown

    def toggle_theme(self):
        if self.theme_switch.get() == 1:
            ctk.set_appearance_mode("dark")
            self.configure(fg_color=BG_COLOR)
        else:
            ctk.set_appearance_mode("light")
            self.configure(fg_color="#F1F5F9") # Light background

if __name__ == "__main__":
    app = SocialMediaManagerUI()
    app.mainloop()
