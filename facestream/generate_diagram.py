"""
Generates architecture_diagram.png using Pillow only.
Run: python generate_diagram.py
"""

from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1200, 900
BG = (15, 15, 25)
SURFACE = (22, 22, 40)
BORDER = (45, 45, 80)
ACCENT = (0, 255, 136)
TEXT = (230, 230, 240)
MUTED = (100, 100, 140)
WHITE = (255, 255, 255)

PURPLE  = (120, 80, 200)
TEAL    = (30, 160, 120)
BLUE    = (40, 120, 200)
AMBER   = (200, 150, 30)
CORAL   = (200, 90, 60)
GREEN   = (60, 160, 80)
GRAY    = (80, 80, 100)

img = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(img)

def font(size=14, bold=False):
    try:
        path = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
        return ImageFont.truetype(path, size)
    except:
        return ImageFont.load_default()

def box(x, y, w, h, fill, border, radius=12, label=None, sublabel=None, label_col=WHITE):
    draw.rounded_rectangle([x, y, x+w, y+h], radius=radius, fill=fill, outline=border, width=2)
    if label:
        f = font(15, bold=True)
        draw.text((x + w//2, y + (20 if sublabel else h//2)), label, font=f, fill=label_col, anchor="mm")
    if sublabel:
        for i, line in enumerate(sublabel):
            f2 = font(11)
            draw.text((x + w//2, y + 36 + i*16), line, font=f2, fill=MUTED, anchor="mm")

def arrow(x1, y1, x2, y2, col=(180,180,220), dashed=False):
    if dashed:
        total = ((x2-x1)**2+(y2-y1)**2)**0.5
        steps = max(1, int(total/12))
        for i in range(steps):
            t0, t1 = i/steps, min(1,(i+0.5)/steps)
            ax, ay = x1+(x2-x1)*t0, y1+(y2-y1)*t0
            bx, by = x1+(x2-x1)*t1, y1+(y2-y1)*t1
            draw.line([ax,ay,bx,by], fill=col, width=2)
    else:
        draw.line([x1,y1,x2,y2], fill=col, width=2)
    # Arrowhead
    import math
    angle = math.atan2(y2-y1, x2-x1)
    size = 10
    for sign in [1,-1]:
        ax = x2 - size*math.cos(angle-sign*0.4)
        ay = y2 - size*math.sin(angle-sign*0.4)
        draw.line([x2,y2,ax,ay], fill=col, width=2)

def label(x, y, text, col=MUTED, size=11, bold=False):
    draw.text((x, y), text, font=font(size, bold), fill=col, anchor="mm")

# Title
draw.text((W//2, 38), "FaceStream — System Architecture", font=font(26, bold=True), fill=ACCENT, anchor="mm")
draw.text((W//2, 66), "Docker Compose · FastAPI · MediaPipe · Pillow (no OpenCV) · PostgreSQL · React", font=font(12), fill=MUTED, anchor="mm")

# Docker Compose outline
draw.rounded_rectangle([20, 90, W-20, H-20], radius=20, fill=None, outline=BORDER, width=2)
label(W//2, 110, "Docker Compose bridge network", col=BORDER, size=11)

# Browser
box(480, 130, 220, 68, (28,28,50), GRAY, label="Browser", sublabel=["getUserMedia() · fetch()  · WebSocket"])

# Frontend container
box(60, 260, 340, 220, (18, 40, 35), TEAL, radius=16, label="Frontend Container  :80")
box(80, 298, 130, 160, (20,55,45), TEAL, radius=10, label="React App", sublabel=["Camera capture","WS send frames","ROI bbox overlay","MJPEG <img> viewer"])
box(230, 298, 150, 160, (20,60,40), GREEN, radius=10, label="Nginx", sublabel=["Serve SPA","Proxy /api/*","WS upgrade","No-cache stream"])

# Backend container
box(450, 260, 680, 340, (30, 20, 55), PURPLE, radius=16, label="Backend Container  :8000")
box(468, 298, 160, 140, (45,28,80), PURPLE, radius=10, label="FastAPI", sublabel=["WS /ws/{session}","GET /stream/{id}","GET /roi/{id}","POST /upload/{id}"])
box(648, 298, 140, 140, (80,40,30), CORAL, radius=10, label="MediaPipe", sublabel=["FaceDetection","model_sel=0","No OpenCV","Rel. bbox"])
box(808, 298, 150, 140, (60,50,15), AMBER, radius=10, label="Pillow", sublabel=["Draw ROI rect","Thick border","JPEG encode","No OpenCV"])
box(978, 298, 132, 140, (20,50,80), BLUE, radius=10, label="Stream Mgr", sublabel=["Frame dict","asyncio.Event","MJPEG gen","frame_generator"])
box(468, 458, 280, 30, (35,25,60), GRAY, radius=6, label="SQLAlchemy 2.0 async · asyncpg", label_col=(180,160,255))

# DB container
box(380, 680, 420, 120, (15, 30, 70), BLUE, radius=16, label="PostgreSQL Container", sublabel=["roi_records: id · session_id · frame_number","x · y · width · height · px_x · px_y","confidence · frame_width · frame_height","pgdata volume → persistent across restarts"])

# Connections
# Browser → Nginx
arrow(590, 198, 330, 260, col=(80,200,140))
label(450, 232, "HTTP :80", col=(80,200,140), size=11)

# Browser → Backend WS (via nginx)
arrow(600, 198, 600, 260, col=AMBER, dashed=True)
label(640, 232, "WS /api/v1/ws/{id}", col=AMBER, size=10)

# Nginx → FastAPI (proxy)
arrow(380, 380, 468, 380, col=MUTED)
label(424, 368, "proxy", col=MUTED, size=10)

# FastAPI → MediaPipe
arrow(628, 368, 648, 368, col=MUTED)

# MediaPipe → Pillow
arrow(720, 368, 808, 368, col=MUTED)
label(764, 356, "np array", col=MUTED, size=10)

# Pillow → Stream Manager
arrow(958, 368, 978, 368, col=MUTED)
label(968, 356, "JPEG", col=MUTED, size=10)

# FastAPI → SQLAlchemy
arrow(548, 440, 548, 458, col=(100,80,160))

# SQLAlchemy → Postgres
arrow(608, 540, 608, 620, col=BLUE)
arrow(608, 620, 600, 680, col=BLUE)
label(648, 614, "asyncpg", col=BLUE, size=11, bold=True)

# MJPEG stream back to browser (right side)
draw.line([1100, 368, 1140, 368], fill=(30,200,120), width=2)
draw.line([1140, 368, 1140, 164], fill=(30,200,120), width=2)
arrow(1140, 164, 700, 164, col=(30,200,120))
label(1140, 268, "MJPEG", col=(30,200,120), size=11, bold=True)
label(1140, 285, "stream", col=(30,200,120), size=11, bold=True)

# ROI data back
draw.line([620, 488, 620, 570], fill=TEAL, width=2, )
draw.line([620, 570, 220, 570], fill=TEAL, width=2)
arrow(220, 570, 200, 480, col=TEAL, dashed=True)
label(420, 558, "GET /roi JSON response", col=TEAL, size=10)

# Legend
lx, ly = 60, 680
draw.rounded_rectangle([lx, ly, lx+300, ly+110], radius=10, fill=SURFACE, outline=BORDER, width=1)
label(lx+150, ly+18, "Legend", col=TEXT, size=13, bold=True)
items = [
    ((30,200,140), "HTTP REST API"),
    (AMBER, "WebSocket (WS) frame ingest"),
    ((30,200,120), "MJPEG annotated video stream"),
    (BLUE, "PostgreSQL (asyncpg)"),
]
for i, (col, txt) in enumerate(items):
    iy = ly+38 + i*18
    draw.line([lx+15, iy, lx+50, iy], fill=col, width=2)
    draw.polygon([(lx+50,iy-4),(lx+60,iy),(lx+50,iy+4)], fill=col)
    draw.text((lx+68, iy), txt, font=font(11), fill=TEXT, anchor="lm")

img.save("/mnt/user-data/outputs/architecture_diagram.png", "PNG", dpi=(150,150))
print("Saved architecture_diagram.png")
