import win32print
from PIL import Image, ImageDraw, ImageFont, ImageOps
from flask import Flask, jsonify, request
from flask_cors import CORS

# ===================================================================
# CONFIGURATION
# ===================================================================
CONFIG = {
    "server": {"port": 38475},

    "label": {"width_mm": 40, "height_mm": 20, "gap_mm": 2},

    "image": {"width_px": 320, "height_px": 160, "invert_colors": True},

    "layout": {
        "margin_top": 6,
        "margin_bottom": 6,
        "margin_left": 6,
        "margin_right": 6,
        "line_spacing": 6,
        "align": "left"
    },

    "fonts": {
        "small": {"file": "arial.ttf", "size": 24},  # لعمر و ID
        "big": {"file": "arial.ttf", "size": 30}     # للاسم
    },

    "tspl": {"direction": 1, "bitmap_x_start": 0, "bitmap_y_start": 0}
}

# ===================================================================
# PRINTER FUNCTIONS
# ===================================================================
def list_windows_printers():
    try:
        printers = win32print.EnumPrinters(2)
        return [printer[2] for printer in printers] if printers else []
    except Exception as e:
        print(f"❌ Error listing printers: {e}")
        return []

def send_to_printer(printer_name, raw_data):
    if not printer_name:
        return False
    try:
        hprinter = win32print.OpenPrinter(printer_name)
        try:
            win32print.StartDocPrinter(hprinter, 1, ("Python TSPL Label", None, "RAW"))
            win32print.StartPagePrinter(hprinter)
            win32print.WritePrinter(hprinter, raw_data)
            win32print.EndPagePrinter(hprinter)
            win32print.EndDocPrinter(hprinter)
        finally:
            win32print.ClosePrinter(hprinter)
        return True
    except Exception as e:
        print(f"❌ Print error: {e}")
        return False

# ===================================================================
# LABEL IMAGE GENERATOR
# ===================================================================
def create_label_image(patient_id, name, age):
    W = CONFIG['image']['width_px']
    H = CONFIG['image']['height_px']
    L, R = CONFIG['layout']['margin_left'], CONFIG['layout']['margin_right']

    img = Image.new('L', (W, H), 0)
    draw = ImageDraw.Draw(img)

    try:
        f_small = ImageFont.truetype(CONFIG['fonts']['small']['file'], CONFIG['fonts']['small']['size'])
        f_big_base = ImageFont.truetype(CONFIG['fonts']['big']['file'], CONFIG['fonts']['big']['size'])
    except:
        print("⚠️ Font load failed, using default")
        f_small = f_big_base = ImageFont.load_default()

    text_name = name
    text_age  = f"Age: {age}"
    text_id   = f"ID: {patient_id}"

    f_big = f_big_base
    max_width = W - (L + R) - 10
    while True:
        bbox_name = draw.textbbox((0, 0), text_name, font=f_big)
        name_w = bbox_name[2] - bbox_name[0]
        if name_w <= max_width or f_big.size <= 14:
            break
        f_big = ImageFont.truetype(CONFIG['fonts']['big']['file'], f_big.size - 2)
    name_h = bbox_name[3] - bbox_name[1]

    bbox_age = draw.textbbox((0,0), text_age, font=f_small)
    age_w = bbox_age[2] - bbox_age[0]
    age_h = bbox_age[3] - bbox_age[1]
    
    bbox_id = draw.textbbox((0,0), text_id, font=f_small)
    id_w = bbox_id[2] - bbox_id[0]
    id_h = bbox_id[3] - bbox_id[1]
    
    spacing_name_line2 = 16
    block_height = name_h + spacing_name_line2 + max(age_h, id_h)
    y_start = (H - block_height) // 2

    x_name = max((W - name_w) // 2, L + 5)
    if x_name + name_w > W - R - 5:
        x_name = W - R - 5 - name_w
    draw.text((x_name, y_start), text_name, font=f_big, fill=255)

    y_line2 = y_start + name_h + spacing_name_line2
    middle_gap = 30
    total_w = age_w + middle_gap + id_w
    x_start = max((W - total_w) // 2, L + 5)
    draw.text((x_start, y_line2), text_age, font=f_small, fill=255)
    draw.text((x_start + age_w + middle_gap, y_line2), text_id, font=f_small, fill=255)

    if CONFIG['image']['invert_colors']:
        return ImageOps.invert(img).convert('1')
    return img.convert('1')

# ===================================================================
# TSPL GENERATOR
# ===================================================================
def get_tspl_for_image(pil_img, copies=1):
    w_mm = CONFIG['label']['width_mm']
    h_mm = CONFIG['label']['height_mm']
    gap = CONFIG['label']['gap_mm']
    dirc = CONFIG['tspl']['direction']
    bx, by = CONFIG['tspl']['bitmap_x_start'], CONFIG['tspl']['bitmap_y_start']
    W, H = pil_img.size
    Wb = (W + 7) // 8

    data = pil_img.tobytes()
    cmds = [
        f"SIZE {w_mm} mm, {h_mm} mm",
        f"GAP {gap} mm, 0 mm",
        f"DIRECTION {dirc}",
        "CLS",
        f"BITMAP {bx},{by},{Wb},{H},0,"
    ]
    tspl = "\r\n".join(cmds).encode("ascii") + data + b"\r\nPRINT " + str(copies).encode() + b"\r\n"
    return tspl

# ===================================================================
# FLASK API
# ===================================================================
app = Flask(__name__)
CORS(app)
PORT = CONFIG['server']['port']

@app.route("/printers", methods=["GET"])
def get_printers():
    return jsonify({"printers": list_windows_printers()})

@app.route("/print_label", methods=["POST"])
def print_label():
    try:
        data = request.json

        # === START: THIS IS THE CRUCIAL BLOCK ===
        # إذا أرسل المستخدم قائمة مرضى
        if isinstance(data, list):
            results = []
            for patient in data:
                pid = patient.get("id_jour")
                nom = patient.get("nom")
                prenom = patient.get("prenom")
                age = patient.get("age")
                printer = patient.get("printer_name")
                copies = int(patient.get("copies", 1))

                if not all([pid, nom, prenom, age, printer]):
                    results.append({"error": "Missing fields", "patient": patient})
                    continue

                full_name = f"{nom} {prenom}"
                img = create_label_image(pid, full_name, age)
                tspl = get_tspl_for_image(img, copies)
                if send_to_printer(printer, tspl):
                    results.append({"status": "Printed", "patient": patient})
                else:
                    results.append({"error": "Printer failed", "patient": patient})
            return jsonify(results), 200
        # === END: CRUCIAL BLOCK ===

        # إذا أرسل المستخدم مريض واحد
        else:
            pid = data.get("id_jour")
            nom = data.get("nom")
            prenom = data.get("prenom")
            age = data.get("age")
            printer = data.get("printer_name")
            copies = int(data.get("copies", 1))
            if not all([pid, nom, prenom, age, printer]):
                return jsonify({"error": "Missing fields"}), 400

            full_name = f"{nom} {prenom}"
            img = create_label_image(pid, full_name, age)
            tspl = get_tspl_for_image(img, copies)
            if send_to_printer(printer, tspl):
                return jsonify({"status": "Printed"}), 200
            return jsonify({"error": "Printer failed"}), 500

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ===================================================================
# MAIN
# ===================================================================
if __name__ == "__main__":
    print("="*50)
    print(" Patient Label Printing Program (V1)")
    print(" Flask API Server Mode")
    print("="*50)
    print(f"Listening on port {PORT}")
    app.run(port=PORT)