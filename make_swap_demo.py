"""Draws the swap demo (own drawing, no third-party art): a little robot with a round badge on its chest.

    python make_swap_demo.py [mascot.png]
    python make_swap_demo.py --banner mascot.png removed.png star.png swap_showcase.png
"""
import sys

from PIL import Image, ImageDraw, ImageFont

W, H, SS = 600, 480, 4
INK, BODY, SIDE, FACE, EYE = (38, 44, 72), (112, 196, 188), (88, 170, 166), (30, 38, 62), (150, 240, 225)


def draw():
    im = Image.new("RGB", (W * SS, H * SS), (255, 244, 222))
    d = ImageDraw.Draw(im)

    def s(*v):
        return [x * SS for x in v]

    def box(xy, r, fill, width=5):
        d.rounded_rectangle(s(*xy), r * SS, fill=fill, outline=INK, width=width * SS)

    def dot(x, y, r, fill, width=0):
        d.ellipse(s(x - r, y - r, x + r, y + r), fill=fill, outline=INK if width else None, width=width * SS)

    d.ellipse(s(-160, 392, 760, 720), fill=(255, 214, 150))              # ground
    d.ellipse(s(178, 428, 422, 456), fill=(236, 186, 122))               # shadow of the robot
    for x, y, r in ((82, 92, 9), (508, 70, 13), (532, 214, 7), (66, 262, 6)):
        dot(x, y, r, (255, 170, 120))
    d.line(s(300, 62, 300, 96), fill=INK, width=6 * SS)                  # antenna
    dot(300, 52, 15, (255, 124, 92), 5)
    box((142, 280, 186, 368), 22, SIDE)                                  # arms
    box((414, 280, 458, 368), 22, SIDE)
    box((232, 414, 282, 446), 14, SIDE)                                  # feet
    box((318, 414, 368, 446), 14, SIDE)
    box((168, 156, 198, 208), 12, SIDE)                                  # ears
    box((402, 156, 432, 208), 12, SIDE)
    box((190, 94, 410, 248), 48, BODY)                                   # head
    box((214, 122, 386, 222), 34, FACE)
    for x in (264, 336):
        d.ellipse(s(x - 13, 146, x + 13, 180), fill=EYE)
    d.arc(s(274, 170, 326, 206), 25, 155, fill=EYE, width=6 * SS)
    box((180, 262, 420, 422), 44, BODY)                                  # chest
    dot(300, 342, 44, (240, 70, 96))                                     # the badge
    return im.reduce(SS)


def banner(before, removed, star, out):
    """Title picture: the three results side by side, cropped to the robot."""
    pw, ph, pad = 440, 440, 40
    im = Image.new("RGB", (3 * pw + 4 * pad, ph + 250), (16, 20, 34))
    d = ImageDraw.Draw(im)

    def text(x, y, s, size, fill):
        try:
            f = ImageFont.truetype("arialbd.ttf", size)
        except OSError:
            f = ImageFont.load_default(size)
        d.text((x, y), s, font=f, fill=fill, anchor="mm")

    text(im.width / 2, 56, 'Tell your AI: "Swap the badge for a star."', 46, (255, 255, 255))
    for i, (name, title) in enumerate(((before, "ORIGINAL"), (removed, "BADGE REMOVED"), (star, "STAR INSTEAD"))):
        x = pad + i * (pw + pad)
        text(x + pw / 2, 126, title, 28, (255, 200, 60))
        im.paste(Image.open(name).convert("RGB").crop((80, 20, 520, 460)), (x, 156))
    text(im.width / 2, ph + 205, "pixelcut swap mascot.png star.png --at 300,342 --shape star --colour \"#ffc83c\"", 26, (205, 232, 220))
    im.save(out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--banner"]:
        banner(*sys.argv[2:6])
    else:
        draw().save(sys.argv[1] if len(sys.argv) > 1 else "mascot.png")
