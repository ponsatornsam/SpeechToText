import tkinter as tk
from PIL import Image, ImageTk
import os
import sys
import time

# Use app_icon.png as the logo for splash
script_dir = os.path.dirname(os.path.abspath(__file__))
img_path = os.path.join(script_dir, "app_icon.png")

if not os.path.exists(img_path):
    print("Logo not found:", img_path)
    sys.exit(1)

root = tk.Tk()
root.title("")
root.overrideredirect(True)  # no border
root.geometry("320x340")
root.configure(bg="#3F42F3")

# center the window
root.update_idletasks()
x = (root.winfo_screenwidth() // 2) - (320 // 2)
y = (root.winfo_screenheight() // 2) - (340 // 2)
root.geometry(f"320x340+{x}+{y}")

# load image
pil_img = Image.open(img_path).convert("RGBA")
# resize to fit nicely
pil_img = pil_img.resize((260, 260), Image.LANCZOS)
tk_img = ImageTk.PhotoImage(pil_img)

label = tk.Label(root, image=tk_img, bg="#3F42F3")
label.pack(pady=20)

# optional small text
text_label = tk.Label(root, text="Speech to Text", fg="white", bg="#3F42F3", font=("Segoe UI", 12, "bold"))
text_label.pack()

root.after(1500, root.destroy)  # close after 1.5 sec
root.mainloop()