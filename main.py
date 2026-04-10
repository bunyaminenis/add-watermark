from tkinter import *
from tkinter import filedialog, messagebox
from PIL import ImageTk, Image, ImageDraw, ImageFont

window = Tk()
window.title("Add Watermark")

base_img = None          # original PIL image (RGBA)
base_path = None
base_tk = None           # PhotoImage for canvas

wm_img = None            # watermark PIL image (RGBA)
wm_tk = None             # PhotoImage for canvas
wm_item = None           # canvas item id

wm_x = 20                # watermark position in ORIGINAL image pixels
wm_y = 20

scale = 1.0              # preview_scale (preview/original)
base_left = 0            # where preview image starts on canvas
base_top = 0

dragging = False
drag_offset_x = 0
drag_offset_y = 0

canvas = Canvas(window, bg="black", height=400, width=500)
canvas.grid(row=0, column=2, rowspan=4, sticky="nsew", padx=(10, 0))
window.grid_columnconfigure(2, weight=1)
window.grid_rowconfigure(0, weight=1)
canvas.base_item = None
canvas.wm_item = None
canvas.dragging = False
canvas.drag_offset_x = 0
canvas.drag_offset_y = 0

window.update_idletasks()

def make_text_watermark(text, font_size=40):
    text = text.strip() or "watermark"

    stroke = 2
    pad = 12
    shadow = 2  # shadow offset

    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        font = ImageFont.load_default()

    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(dummy)

    # bbox can start negative -> we must offset when drawing
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=stroke)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    # Allocate enough space for padding + shadow
    img_w = text_w + pad * 2 + shadow
    img_h = text_h + pad * 2 + shadow

    img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Shift text so bbox fits inside the image
    x = pad - bbox[0]
    y = pad - bbox[1]

    # Shadow + main text
    draw.text((x + shadow, y + shadow), text, font=font, fill=(0, 0, 0, 150))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 200),
              stroke_width=stroke, stroke_fill=(0, 0, 0, 180))

    return img

def render_base_preview():
    global base_tk, scale, base_left, base_top

    canvas.delete("all")

    if base_img is None:
        canvas.create_text(20, 20, anchor="nw", text="Upload an image.")
        return

    # Fit to canvas
    cw = max(1, canvas.winfo_width())
    ch = max(1, canvas.winfo_height())

    scale = min(cw / base_img.width, ch / base_img.height)
    scale = min(scale, 1.0)  # no upscale

    pw, ph = int(base_img.width * scale), int(base_img.height * scale)
    preview = base_img.resize((pw, ph), Image.LANCZOS)

    base_tk = ImageTk.PhotoImage(preview)

    # center image
    base_left = (cw - pw) // 2
    base_top = (ch - ph) // 2

    canvas.create_image(base_left, base_top, image=base_tk, anchor="nw")

def draw_watermark_preview():
    global wm_img, wm_tk, wm_item
    WM_SIZE_RATIO = 0.08

    if base_img is None:
        return

    if canvas.winfo_width() < 50 or canvas.winfo_height() < 50:
        return

    text = text_entry.get().strip()
    if not text:
        return

    target_font_size = int(base_img.width * WM_SIZE_RATIO)
    wm_img = make_text_watermark(text, font_size=target_font_size)

    # scale watermark for preview
    wm_pw = max(1, int(wm_img.width * scale))
    wm_ph = max(1, int(wm_img.height * scale))
    wm_preview = wm_img.resize((wm_pw, wm_ph), Image.LANCZOS)

    wm_tk = ImageTk.PhotoImage(wm_preview)

    # convert original coords -> canvas coords
    cx = base_left + int(wm_x * scale)
    cy = base_top + int(wm_y * scale)

    wm_item = canvas.create_image(cx, cy, image=wm_tk, anchor="nw")
    canvas.tag_raise(wm_item)  # ← PATCH 3 (put watermark above base image)

def update_preview():
    render_base_preview()
    draw_watermark_preview()

def upload_image():
    global base_img, base_path, wm_x, wm_y
    path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp")])
    if not path:
        return
    base_path = path
    base_img = Image.open(path).convert("RGBA")
    wm_x, wm_y = 20, 20

    window.update_idletasks()
    update_preview()

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def on_mouse_down(event):
    global dragging, drag_offset_x, drag_offset_y

    if wm_item is None:
        return
    x1, y1, x2, y2 = canvas.bbox(wm_item)
    if x1 <= event.x <= x2 and y1 <= event.y <= y2:
        dragging = True
        drag_offset_x = event.x - x1
        drag_offset_y = event.y - y1

def on_mouse_drag(event):
    global wm_x, wm_y

    if not dragging or wm_item is None or base_img is None:
        return

    # preview watermark size
    wm_pw = int(wm_img.width * scale)
    wm_ph = int(wm_img.height * scale)

    # base preview size
    pw = int(base_img.width * scale)
    ph = int(base_img.height * scale)

    # desired new canvas position
    new_cx = event.x - drag_offset_x
    new_cy = event.y - drag_offset_y

    # clamp inside preview image
    new_cx = clamp(new_cx, base_left, base_left + pw - wm_pw)
    new_cy = clamp(new_cy, base_top,  base_top  + ph - wm_ph)

    canvas.coords(wm_item, new_cx, new_cy)

    # convert canvas -> original coords
    wm_x = int((new_cx - base_left) / scale)
    wm_y = int((new_cy - base_top) / scale)

def on_mouse_up(event):
    global dragging
    dragging = False

def save_image():
    if base_img is None or wm_img is None:
        messagebox.showwarning("Missing", "Upload an image and enter watermark text first.")
        return

    out = base_img.copy()
    out.paste(wm_img, (wm_x, wm_y), wm_img)

    path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg")]
    )
    if not path:
        return

    ext = path.lower().split(".")[-1]
    if ext in ("jpg", "jpeg"):
        out.convert("RGB").save(path, quality=95)
    else:
        out.save(path)

    messagebox.showinfo("Saved", "Watermarked image saved!")

add_button = Button(text="Add Image", width=22, highlightthickness=0, command=upload_image)
add_button.grid(row=0, column=0, sticky="w")

text_box = LabelFrame(text="Watermark")
text_box.grid(row=1, column=0, sticky="w")

Label(text_box, text="Text: ").grid(row=0, column=0, sticky="w")

text_entry = Entry(text_box, width=22)
text_entry.grid(row=0, column=1, sticky="w")
text_entry.bind("<KeyRelease>", lambda e: update_preview())

save_button = Button(window, text="Save Image", command=save_image)
save_button.grid(row=2, column=0, sticky="w", pady=(10, 0))

canvas.bind("<ButtonPress-1>", on_mouse_down)
canvas.bind("<B1-Motion>", on_mouse_drag)
canvas.bind("<ButtonRelease-1>", on_mouse_up)

window.bind("<Configure>", lambda e: update_preview())

window.mainloop()