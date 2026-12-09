"""TW アバター シミュレーター（試作）

オフラインで動く Windows 桌面アプリ。ユーザーが選んだローカルの素材フォルダーの
pack.json と透過 PNG を読み込み、キャラクターと帽子を Canvas に合成して表示する。
外部URL・HTTP・CDNは使わない。tkinter と標準ライブラリのみを使用する。
"""
import json
import os
import struct
import zlib

import tkinter as tk
from tkinter import filedialog

# 背景色（Canvas と合成用。hex "#e8e8e8" と一致）。
BACKGROUND = (232, 232, 232)
CANVAS_BG = "#e8e8e8"


class PackError(Exception):
    """パック読み込み時のエラー。日本語メッセージを添える。"""


# ---------------------------------------------------------------------------
# PNG デコード（8ビット、RGB / RGBA、非インタラースレッド、フィルタ 0〜4）
# ---------------------------------------------------------------------------
def _paeth(a, b, c):
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter_row(filtered, prev_row, stride, filter_type):
    out = bytearray(len(filtered))
    for i in range(len(filtered)):
        x = i % stride
        a = out[i - stride] if x >= stride else 0
        b = prev_row[i] if prev_row is not None else 0
        c = prev_row[i - stride] if (prev_row is not None and x >= stride) else 0
        t = filtered[i]
        if filter_type == 0:
            val = t
        elif filter_type == 1:
            val = t + a
        elif filter_type == 2:
            val = t + b
        elif filter_type == 3:
            val = t + (a + b) // 2
        else:  # 4 (Paeth)
            val = t + _paeth(a, b, c)
        out[i] = val & 0xFF
    return out


def decode_png(path):
    """透過 PNG をデコードして (width, height, pixels) を返す。
    pixels は行リストで、各要素は (r, g, b, a) のタプル。
    """
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise PackError("画像ファイルが正しく読み込めません")
    width = height = bit_depth = color_type = None
    idat = b""
    pos = 8
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk_data = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            (width, height, bit_depth, color_type,
             _compression, _filter, _interlace) = struct.unpack(">IIBBBBB", chunk_data[:13])
        elif tag == b"IDAT":
            idat += chunk_data
        elif tag == b"IEND":
            break
    if width is None:
        raise PackError("画像ファイルが正しく読み込めません")
    if bit_depth != 8:
        raise PackError("画像ファイルが正しく読み込めません")
    if color_type == 6:
        bpp = 4
    elif color_type == 2:
        bpp = 3
    else:
        raise PackError("画像ファイルが正しく読み込めません")
    try:
        raw = zlib.decompress(idat)
    except zlib.error:
        raise PackError("画像ファイルが正しく読み込めません")
    stride = width * bpp
    pixels = []
    prev = None
    i = 0
    for _ in range(height):
        if i + 1 + stride > len(raw):
            raise PackError("画像ファイルが正しく読み込めません")
        filter_type = raw[i]
        i += 1
        filtered = raw[i:i + stride]
        i += stride
        row = _unfilter_row(filtered, prev, stride, filter_type)
        row_pixels = []
        for x in range(width):
            off = x * bpp
            if bpp == 4:
                row_pixels.append((row[off], row[off + 1], row[off + 2], row[off + 3]))
            else:
                row_pixels.append((row[off], row[off + 1], row[off + 2], 255))
        pixels.append(row_pixels)
        prev = row
    return width, height, pixels


# ---------------------------------------------------------------------------
# 合成（アルファ合成）
# ---------------------------------------------------------------------------
def blend_pixel(layer, bg):
    """layer (r,g,b,a) を bg (r,g,b) 上にアルファ合成して (r,g,b) を返す。"""
    r, g, b, a = layer
    if a == 0:
        return bg
    if a == 255:
        return (r, g, b)
    alpha = a / 255.0
    return (
        int(round(r * alpha + bg[0] * (1.0 - alpha))),
        int(round(g * alpha + bg[1] * (1.0 - alpha))),
        int(round(b * alpha + bg[2] * (1.0 - alpha))),
    )


def draw_layer(buffer, pixels, w, h, off_x, off_y):
    """pixels を canvas の (off_x, off_y) にアルファ合成で描画する。"""
    canvas_h = len(buffer)
    canvas_w = len(buffer[0]) if canvas_h else 0
    for y in range(h):
        for x in range(w):
            cx = off_x + x
            cy = off_y + y
            if 0 <= cx < canvas_w and 0 <= cy < canvas_h:
                buffer[cy][cx] = blend_pixel(pixels[y][x], buffer[cy][cx])


def compose(canvas_w, canvas_h, background, character, hat=None):
    """background を canvas_size のサイズで作り、character と hat を合成する。
    character: pixels, width, height, position(x,y), head_anchor(x,y)
    hat: pixels, width, height, attachment_anchor(x,y)（None で無し）
    戻り値は canvas_h x canvas_w の (r,g,b) タプルの行リスト。
    """
    buffer = [[background for _ in range(canvas_w)] for _ in range(canvas_h)]
    draw_layer(buffer, character["pixels"], character["width"], character["height"],
               character["position"][0], character["position"][1])
    if hat is not None:
        hat_x = (character["position"][0] + character["head_anchor"][0]
                 - hat["attachment_anchor"][0])
        hat_y = (character["position"][1] + character["head_anchor"][1]
                 - hat["attachment_anchor"][1])
        draw_layer(buffer, hat["pixels"], hat["width"], hat["height"], hat_x, hat_y)
    return buffer


# ---------------------------------------------------------------------------
# パスの安全な解決（パック外への脱出を拒否）
# ---------------------------------------------------------------------------
def safe_resolve(pack_root, rel_path):
    """pack_root 内の相対パスを絶対パスとして解決して返す。
    絶対パス・トラベサル(`..`)・パック外へ脱出するシンボリックリンクを拒否する。
    """
    pack_root = os.path.realpath(pack_root)
    if not rel_path:
        raise PackError("パスが指定されていません")
    if os.path.isabs(rel_path):
        raise PackError("パック外を指すパスは許可しません")
    parts = rel_path.replace("\\", "/").split("/")
    if any(p == ".." for p in parts):
        raise PackError("パック外を指すパスは許可しません")
    candidate = os.path.normpath(os.path.join(pack_root, rel_path))
    resolved = os.path.realpath(candidate)
    if resolved != pack_root and not resolved.startswith(pack_root + os.sep):
        raise PackError("パック外を指すパスは許可しません")
    return resolved


# ---------------------------------------------------------------------------
# pack.json の読み込み
# ---------------------------------------------------------------------------
class Pack:
    def __init__(self, pack_dir, canvas_size, character, hats):
        self.pack_dir = pack_dir
        self.canvas_size = canvas_size
        self.character = character
        self.hats = hats


def load_pack(pack_dir):
    """pack.json と画像を読み込み、画像をデコードした Pack を返す。"""
    pack_dir = os.path.realpath(pack_dir)
    if not os.path.isdir(pack_dir):
        raise PackError("素材フォルダーが見つかりません")
    pack_json = os.path.join(pack_dir, "pack.json")
    if not os.path.isfile(pack_json):
        raise PackError("pack.json がありません")
    try:
        with open(pack_json, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise PackError("pack.json の形式が不正です") from e

    if data.get("schema_version") != 1:
        raise PackError("サポートされていない pack.json バージョンです")

    try:
        canvas_size = list(data["canvas_size"])
        character = data["character"]
        hats = data["hats"]
    except (KeyError, TypeError) as e:
        raise PackError("pack.json の形式が不正です") from e

    # キャラクター
    char_image = safe_resolve(pack_dir, character["image_path"])
    if not os.path.isfile(char_image):
        raise PackError("キャラクター画像がありません")
    char_width, char_height, char_pixels = decode_png(char_image)
    character = dict(character)
    character["image_path"] = char_image
    character["width"] = char_width
    character["height"] = char_height
    character["pixels"] = char_pixels

    # 帽子
    raw_hats = data["hats"]
    hats = []
    for hat in raw_hats:
        hat_image = safe_resolve(pack_dir, hat["image_path"])
        if not os.path.isfile(hat_image):
            raise PackError("帽子画像がありません")
        hat_width, hat_height, hat_pixels = decode_png(hat_image)
        hats.append(dict(hat))
        hats[-1]["image_path"] = hat_image
        hats[-1]["width"] = hat_width
        hats[-1]["height"] = hat_height
        hats[-1]["pixels"] = hat_pixels

    return Pack(pack_dir, canvas_size, character, hats)


def default_pack_dir():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_pack")


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------
def _buffer_to_ppm(buffer, width, height):
    """(r,g,b) タプルの行リストを P6 (バイナリ PPM) バイストに転換する。"""
    out = bytearray()
    out += b"P6\n"
    out += f"{width} {height}\n".encode("ascii")
    out += b"255\n"
    for row in buffer:
        for r, g, b in row:
            out += bytes([r, g, b])
    return bytes(out)


class AvatarApp:
    """パックを読み込み、帽子の切り替えに応じて Canvas に合成結果を表示する。"""

    def __init__(self, root=None, pack_path=None):
        self.root = root if root is not None else tk.Tk()
        self.root.title("TW アバター（試作）")
        self.pack_path = pack_path if pack_path is not None else default_pack_dir()
        self.pack = None
        self.hat_index = None
        self._image = None
        self._build_ui()
        self.set_pack_path(self.pack_path)

    def _build_ui(self):
        main = tk.Frame(self.root, padx=12, pady=12)
        main.pack(fill="both", expand=True)

        top = tk.Frame(main)
        top.pack(fill="x")
        self.path_label = tk.Label(top, text="パック: ")
        self.path_label.pack(side="left")
        self.path_text = tk.Label(top, text=self.pack_path, anchor="w")
        self.path_text.pack(side="left", fill="x", expand=True)
        tk.Button(top, text="別のパックを指定", command=self._browse_pack).pack(side="right")

        self.hat_frame = tk.Frame(main)
        self.hat_frame.pack(fill="x", pady=(8, 0))
        self.hat_buttons = []
        self._build_hat_buttons()

        self.status = tk.Label(main, text="", anchor="w", fg="#444")
        self.status.pack(fill="x", pady=(8, 0))

        self.canvas = tk.Canvas(main, width=128, height=128, bg=CANVAS_BG,
                                highlightthickness=1)
        self.canvas.pack(pady=(8, 0))

    def _build_hat_buttons(self):
        for b in self.hat_buttons:
            b.destroy()
        self.hat_buttons = []
        # 帽子なし
        btn = tk.Button(self.hat_frame, text="帽子なし",
                        command=lambda: self.set_hat(None))
        btn.pack(side="left", padx=(0, 6))
        self.hat_buttons.append(btn)
        if self.pack is not None:
            for i, hat in enumerate(self.pack.hats):
                btn = tk.Button(self.hat_frame, text=hat["name"],
                                command=lambda i=i: self.set_hat(i))
                btn.pack(side="left", padx=(0, 6))
                self.hat_buttons.append(btn)
        self._update_hat_buttons()

    def _update_hat_buttons(self):
        for i, btn in enumerate(self.hat_buttons):
            if i == 0:
                is_selected = self.hat_index is None
            else:
                is_selected = self.hat_index == i - 1
            btn.config(
                bg="#cfe8c5" if is_selected else "#e0e0e0",
                activebackground="#cfe8c5" if is_selected else "#e0e0e0",
            )

    def _browse_pack(self):
        path = filedialog.askdirectory(parent=self.root, title="パックを指定")
        if path:
            self.set_pack_path(path)

    def set_pack_path(self, path):
        """パックのフォルダーを指定し読み込み直す。"""
        try:
            pack = load_pack(path)
        except PackError as e:
            self.show_error(str(e))
            return
        self.pack = pack
        self.pack_path = path
        self.path_text.config(text=path)
        self.hat_index = None
        width, height = pack.canvas_size
        self.canvas.config(width=width, height=height)
        self.show_status(f"パックを読み込みました: {self.pack_path}")
        self._build_hat_buttons()
        self.render()

    def show_error(self, message):
        self.status.config(text=message, fg="#b00020")

    def show_status(self, message):
        self.status.config(text=message, fg="#444")

    def set_hat(self, hat_index):
        """帽子の選択を切り替える。None で帽子なし。"""
        if self.pack is None:
            self.show_error("パックが読み込まれていないため帽子を切り替えられません")
            return
        self.hat_index = hat_index
        self._update_hat_buttons()
        self.render()

    def _current_hat(self):
        if self.pack is None or self.hat_index is None:
            return None
        return self.pack.hats[self.hat_index]

    def render(self):
        """合成を Canvas に描画する。"""
        if self.pack is None:
            self.canvas.delete("all")
            return
        buffer = compose(*self.pack.canvas_size, BACKGROUND, self.pack.character,
                         self._current_hat())
        self._buffer = buffer
        width, height = self.pack.canvas_size
        ppm_bytes = _buffer_to_ppm(buffer, width, height)
        image = tk.PhotoImage(data=ppm_bytes, format="PPM")
        self._image = image
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=image)
        self.canvas.update_idletasks()

    def close(self):
        self._image = None
        self.root.destroy()


def main():
    app = AvatarApp()
    app.root.protocol("WM_DELETE_WINDOW", app.close)
    app.root.mainloop()


if __name__ == "__main__":
    main()
