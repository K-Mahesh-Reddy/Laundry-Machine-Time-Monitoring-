import tkinter as tk

class WashingMachinePanelCountdown:
    def __init__(self, root):
        self.root = root
        self.root.title("Washing Machine Countdown Timer")
        self.root.configure(bg="#111315")
        
        self.fullscreen = True
        self.root.attributes("-fullscreen", True)
        self.root.bind("<Escape>", self.exit_fullscreen)
        self.root.bind("<F11>", self.toggle_fullscreen)

        self.canvas = tk.Canvas(root, bg="#111315", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # --- CHANGE THIS VALUE TO WHATEVER YOU WANT ---
        self.START_MINUTES = 45 
        # ----------------------------------------------
        
        self.power_on = True
        self.remaining_minutes = self.START_MINUTES
        self.is_running = False          
        
        self.root.bind("<Configure>", self.draw_panel)
        self.start_timer_loop()

    def exit_fullscreen(self, event=None):
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)
        self.root.geometry("1280x720")

    def toggle_fullscreen(self, event=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def toggle_power(self, event=None):
        self.power_on = not self.power_on
        if self.power_on:
            # When turning back on, restart the machine with the START_MINUTES value
            self.remaining_minutes = self.START_MINUTES
            self.is_running = False
        else:
            # When turning off, stop the timer
            self.is_running = False
            
        self.draw_panel()

    def create_rounded_rect(self, x1, y1, x2, y2, r=10, **kwargs):
        points = [
            x1+r, y1, x2-r, y1, x2, y1, x2, y1+r,
            x2, y2-r, x2, y2, x2-r, y2, x1+r, y2,
            x1, y2, x1, y2-r, x1, y1+r, x1, y1
        ]
        return self.canvas.create_polygon(points, smooth=True, **kwargs)

    def draw_panel(self, event=None):
        self.canvas.delete("all")
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        if W < 100 or H < 100:
            return

        y_offset = H * 0.25  
        self.canvas.create_rectangle(0, y_offset, W, y_offset + H * 0.08, fill="#25282c", outline="")
        self.canvas.create_rectangle(0, y_offset + H * 0.08, W, y_offset + H * 0.105, fill="#d4a373", outline="#b5835a")
        
        panel_top = y_offset + (H * 0.105)
        panel_bottom = y_offset + (H * 0.56)
        self.canvas.create_rectangle(0, panel_top, W, panel_bottom, fill="#22252a", outline="#383c42", width=2)
        
        for i in range(int(panel_top), int(panel_bottom), 6):
            self.canvas.create_line(0, i, W, i, fill="#26292e", width=1)

        self.canvas.create_rectangle(0, panel_bottom, W, H, fill="#0c0e10", outline="#1a1d20", width=4)
        for gx in range(0, int(W * 0.55), 8):
            for gy in range(int(panel_bottom + (H * 0.32)), H, 8):
                self.canvas.create_oval(gx, gy, gx+3, gy+3, fill="#22262a", outline="")

        f_scale = W / 1280.0
        font_main = ("Segoe UI", max(9, int(13 * f_scale)), "bold")
        font_sub = ("Segoe UI", max(8, int(10 * f_scale)))
        font_small = ("Segoe UI", max(7, int(9 * f_scale)))

        px, py, pr = W * 0.075, y_offset + (H * 0.33), W * 0.042
        self.canvas.create_oval(px-pr, py-pr, px+pr, py+pr, fill="#d8dce0", outline="#8c9298", width=3)
        self.canvas.create_oval(px-pr*0.72, py-pr*0.72, px+pr*0.72, py+pr*0.72, fill="#2b2e33", outline="#555", width=2, tags="power_btn")
        self.canvas.create_arc(px-pr*0.35, py-pr*0.35, px+pr*0.35, py+pr*0.35, start=120, extent=300, style=tk.ARC, outline="#b0b5ba", width=2, tags="power_btn")
        self.canvas.create_line(px, py-pr*0.42, px, py, fill="#b0b5ba", width=2, tags="power_btn")
        self.canvas.tag_bind("power_btn", "<Button-1>", self.toggle_power)

        col1 = [("1", "Normal", ""), ("2", "Quick Wash", ""), ("3", "Duvet", "(Blanket)"), ("4", "Tub Clean", "(Descaling)")]
        col2 = [("5", "Spin Only", ""), ("6", "Gentle", "(Saree)"), ("7", "Eco Wash", ""), ("8", "Hard Water", "")]
        row_ys = [y_offset + H * 0.21, y_offset + H * 0.28, y_offset + H * 0.35, y_offset + H * 0.42]
        box_s = W * 0.020

        x_c1 = W * 0.145
        for idx, (num, title, sub) in enumerate(col1):
            ry = row_ys[idx]
            self.create_rounded_rect(x_c1, ry-box_s/2, x_c1+box_s, ry+box_s/2, r=4, fill="#22252a", outline="#cfd4d8", width=2)
            self.canvas.create_text(x_c1+box_s/2, ry, text=num, fill="#cfd4d8", font=font_main)
            self.canvas.create_text(x_c1+box_s+10, ry, text=f"{title} {sub}".strip(), fill="#cfd4d8", font=font_main, anchor="w")

        x_c2 = W * 0.28
        for idx, (num, title, sub) in enumerate(col2):
            ry = row_ys[idx]
            if num == "5":
                self.create_rounded_rect(x_c2, ry-box_s/2, x_c2+box_s, ry+box_s/2, r=4, fill="#22252a", outline="#cfd4d8", width=2)
                self.canvas.create_text(x_c2+box_s/2, ry, text=num, fill="#cfd4d8", font=font_main)
            else:
                self.create_rounded_rect(x_c2, ry-box_s/2, x_c2+box_s, ry+box_s/2, r=4, fill="#cfd4d8", outline="#cfd4d8", width=1)
                self.canvas.create_text(x_c2+box_s/2, ry, text=num, fill="#22252a", font=font_main)
            self.canvas.create_text(x_c2+box_s+10, ry, text=f"{title} {sub}".strip(), fill="#cfd4d8", font=font_main, anchor="w")

        led_x, led_y = W * 0.415, y_offset + (H * 0.245)
        led_w, led_h = W * 0.115, H * 0.095
        self.create_rounded_rect(led_x-8, led_y-8, led_x+led_w+8, led_y+led_h+8, r=6, fill="#141814", outline="#2c3136", width=2)

        icon_y = y_offset + (H * 0.355)
        for i, lbl in enumerate(["👕", "🧺", "🌀"]):
            ix = led_x + (i + 0.5) * (led_w / 3)
            self.canvas.create_text(ix, icon_y, text=lbl, fill="#a5acb2", font=font_sub)

        pb_x1, pb_y1 = W * 0.428, y_offset + (H * 0.385)
        pb_x2, pb_y2 = W * 0.498, y_offset + (H * 0.445)
        self.create_rounded_rect(pb_x1, pb_y1, pb_x2, pb_y2, r=8, fill="#32373d", outline="#b8bec4", width=2)
        self.canvas.create_text((pb_x1+pb_x2)/2, (pb_y1+pb_y2)/2, text="⚙", fill="#cfd4d8", font=("Segoe UI", int(18*f_scale)))
        self.canvas.create_text((pb_x1+pb_x2)/2, pb_y2 + 16*f_scale, text="Program", fill="#cfd4d8", font=font_main)

        cols_x = [W * 0.585, W * 0.66, W * 0.73, W * 0.80]
        r_ys = [y_offset + H * 0.205, y_offset + H * 0.265, y_offset + H * 0.325]
        matrix_data = [["5 6 🪣", "3 High", "3", "3 High"], ["3 4 🪣", "2 Mid", "2", "2 Mid"], ["1 2 🪣", "1 Low", "1", "1 Low"]]
        for r_idx, row in enumerate(matrix_data):
            for c_idx, val in enumerate(row):
                self.canvas.create_text(cols_x[c_idx], r_ys[r_idx], text=val, fill="#cfd4d8", font=font_sub)

        btn_labels = [("Water", "level", "* Manual Fill", "🪣"), ("Wash", "", "* Aqua Reserve", "🫧"), ("Rinse", "time", "* Rinse+Spin", "💧"), ("Spin", "", "* Turbo Spin", "🌀")]
        bw, bh = W * 0.062, H * 0.06
        by = y_offset + (H * 0.385)
        for c_idx, (t1, t2, sub_t, ico) in enumerate(btn_labels):
            bx = cols_x[c_idx] - bw/2
            self.create_rounded_rect(bx, by, bx+bw, by+bh, r=8, fill="#32373d", outline="#b8bec4", width=2)
            self.canvas.create_text(bx+bw/2, by+bh/2, text=ico, fill="#cfd4d8", font=("Segoe UI", int(16*f_scale)))
            self.canvas.create_text(bx+bw/2, by+bh+15*f_scale, text=f"{t1} {t2}".strip(), fill="#cfd4d8", font=font_main)
            self.canvas.create_text(bx+bw/2, by+bh+34*f_scale, text=sub_t, fill="#9da3a8", font=font_small)

        sx, sy, sr = W * 0.895, y_offset + (H * 0.33), W * 0.042
        self.canvas.create_oval(sx-sr, sy-sr, sx+sr, sy+sr, fill="#d8dce0", outline="#8c9298", width=3)
        self.canvas.create_oval(sx-sr*0.72, sy-sr*0.72, sx+sr*0.72, sy+sr*0.72, fill="#32363b", outline="#555", width=2, tags="start_btn")
        self.canvas.create_text(sx, sy, text="▶‖", fill="#cfd4d8", font=("Segoe UI", int(15*f_scale), "bold"), tags="start_btn")
        self.canvas.create_text(sx, by+bh+32*f_scale, text="* Hold 3 seconds", fill="#9da3a8", font=font_small)
        self.canvas.tag_bind("start_btn", "<Button-1>", self.toggle_start_pause)

        self.render_timer_digits()
        self.render_status_indicator()

    def render_timer_digits(self):
        self.canvas.delete("clock_led")
        # If power is off, do not draw the digits (screen turns off)
        if not self.power_on:
            return
            
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        if W < 100 or H < 100:
            return

        y_offset = H * 0.25
        led_x, led_y = W * 0.415, y_offset + (H * 0.245)
        led_w, led_h = W * 0.115, H * 0.095
        
        time_str = f"{self.remaining_minutes:02d}"
        d_w = led_w * 0.32
        d_h = led_h * 0.82
        start_x = led_x + led_w * 0.18
        y_pos = led_y + (led_h - d_h) / 2

        positions = [start_x, start_x + d_w * 1.3]

        for i, ch in enumerate(time_str):
            self.draw_7seg_tagged(positions[i], y_pos, d_w, d_h, ch)

    def render_status_indicator(self):
        self.canvas.delete("status_led")
        # If power is off, do not draw the status indicator
        if not self.power_on:
            return
            
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        if W < 100 or H < 100:
            return

        y_offset = H * 0.25
        led_x, led_y = W * 0.415, y_offset + (H * 0.245)
        
        ind_x = led_x + 75
        ind_y = led_y - 23
        r = 4.5
        
        color = "#ff0000" if self.is_running else "#241818" 
        outline_col = "#ff4747" if self.is_running else "#382525"
        
        self.canvas.create_oval(ind_x-r, ind_y-r, ind_x+r, ind_y+r, fill=color, outline=outline_col, width=1.5, tags="status_led")
        self.canvas.create_text(ind_x + 10, ind_y, text="ON", fill="#9da3a8", font=("Segoe UI", int(8 * (W / 1280.0))), anchor="w", tags="status_led")

    def draw_7seg_tagged(self, x, y, w, h, char, color="#84ff00", off_color="#1d2418"):
        t = max(3, w * 0.17)
        gap = max(1, t * 0.18)
        segs = {
            'A': [x+gap+t/2, y, x+w-gap-t/2, y, x+w-gap-t, y+t, x+gap+t, y+t],
            'B': [x+w, y+gap+t/2, x+w, y+h/2-gap, x+w-t, y+h/2-gap-t/2, x+w-t, y+gap+t],
            'C': [x+w, y+h/2+gap, x+w, y+h-gap-t/2, x+w-t, y+h-gap-t, x+w-t, y+h/2+gap+t/2],
            'D': [x+gap+t, y+h-t, x+w-gap-t, y+h-t, x+w-gap-t/2, y+h, x+gap+t/2, y+h],
            'E': [x, y+h/2+gap, x+t, y+h/2+gap+t/2, x+t, y+h-gap-t, x, y+h-gap-t/2],
            'F': [x, y+gap+t/2, x+t, y+gap+t, x+t, y+h/2-gap-t/2, x, y+h/2-gap],
            'G': [x+gap+t/2, y+h/2, x+gap+t, y+h/2-t/2, x+w-gap-t, y+h/2-t/2, x+w-gap-t/2, y+h/2, x+w-gap-t, y+h/2+t/2, x+gap+t, y+h/2+t/2]
        }
        char_map = {
            '0': 'ABCDEF', '1': 'BC', '2': 'ABGED', '3': 'ABGCD',
            '4': 'FGBC', '5': 'AFGCD', '6': 'AFGCDE', '7': 'ABC',
            '8': 'ABCDEFG', '9': 'ABCDFG'
        }
        active = char_map.get(char, '') if self.power_on else ''
        for s_name, coords in segs.items():
            fill_col = color if s_name in active else off_color
            self.canvas.create_polygon(coords, fill=fill_col, outline="", tags="clock_led")

    def toggle_start_pause(self, event=None):
        # Do nothing if the machine is powered off
        if not self.power_on:
            return
        
        # If timer is 0, reset to START_MINUTES before starting
        if self.remaining_minutes == 0:
            self.remaining_minutes = self.START_MINUTES
            
        self.is_running = not self.is_running
        self.render_status_indicator()

    def start_timer_loop(self):
        if self.power_on and self.is_running and self.remaining_minutes > 0:
            self.remaining_minutes -= 1
            self.render_timer_digits()
            
            # When the timer reaches 00, turn off the machine
            if self.remaining_minutes == 0:
                self.is_running = False
                self.power_on = False
                self.render_status_indicator()
                self.render_timer_digits()
        
        # Set to 1000 for 1-second ticks (for testing). Change to 60000 for real 1-minute ticks.
        self.root.after(60000, self.start_timer_loop)

if __name__ == "__main__":
    root = tk.Tk()
    app = WashingMachinePanelCountdown(root)
    root.mainloop()
