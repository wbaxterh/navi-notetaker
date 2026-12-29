"""Build the looping Navi sprite atlas and preview with Pillow (build time only)."""
from math import cos, sin, tau
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

SIZE, SCALE, COUNT = 180, 4, 120
HERE = Path(__file__).parent
RNG = Random(37)
DUST = [(RNG.random(), RNG.choice([-1, 1]), RNG.uniform(9, 39), RNG.uniform(1.6, 4.5))
        for _ in range(31)]


def frame(index):
    t = tau * index / COUNT
    im = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE))
    draw = ImageDraw.Draw(im)
    yaw = .34 * sin(t)
    pitch = -.09 + .09 * sin(2*t)
    roll = .09 * sin(t + .7)
    ox, oy = 90 + 6*sin(t), 80 + 6*cos(2*t)

    def project(x, y, z):
        x, z = x*cos(yaw) + z*sin(yaw), z*cos(yaw) - x*sin(yaw)
        y, z = y*cos(pitch) - z*sin(pitch), y*sin(pitch) + z*cos(pitch)
        s = 240 / (240 - z)
        return ((ox + s*(x*cos(roll)-y*sin(roll)))*SCALE,
                (oy + s*(x*sin(roll)+y*cos(roll)))*SCALE)

    def oval(x, y, z, rx, ry, color):
        a, b = project(x, y, z)
        draw.ellipse((a-rx*SCALE, b-ry*SCALE, a+rx*SCALE, b+ry*SCALE), fill=color)

    def curve(a, b, c, d):
        for i in range(33):
            u = i/32
            v = 1-u
            yield tuple(v**3*p + 3*v*v*u*q + 3*v*u*u*r + u**3*s for p,q,r,s in zip(a,b,c,d))

    def blend(a, b, f):
        return tuple(round(x*(1-f)+y*f) for x,y in zip(a,b))

    def star(x, y, r, color):
        draw.polygon([((x + r*cos(i*tau/8)*(1 if i%2 == 0 else .31))*SCALE,
                       (y + 1.25*r*sin(i*tau/8)*(1 if i%2 == 0 else .31))*SCALE)
                      for i in range(8)], fill=color)

    for i, (offset, sign, spread, radius) in enumerate(DUST):
        age = (offset + 3*index/COUNT) % 1
        x = 90 + sign * (spread + 14*age) + 7*sin(t + i + age*5)
        y = 88 + age * 83 + 5*cos(2*t + i)
        r = radius * sin(age*tau/2)**.6 * (.72 + .27*cos(i+6*t))
        if r > .6:
            star(x, y, r, ("#84f5da", "#c6a2ff", "#ffdc85", "#fff1ba")[i%4])

    # Curved moth wings with fine veins and little crescent markings.
    for sign in (-1, 1):
        for lower in (True, False):
            phase = 3*t + (.65 if lower else 0)
            hinge = .54 + .51*sin(phase)

            def wing(u, v):
                return project(sign*(6 + u*cos(hinge)), v + u*.16*sin(phase),
                               -6 - u*sin(hinge) + 5*sin(u/18))

            tip = (44, 32) if lower else (63, -47)
            root = (0, 5)
            left, right = (((31, -5), (55, 5)), ((8, 24), (23, 46))) if lower else (
                ((10, -26), (35, -61)), ((2, 15), (64, -1)))
            edge = list(curve(root, *left, tip)) + list(curve(tip, *reversed(right), root))
            center = (25, 16 if lower else -19)
            for i in range(30):
                f = i/30
                points = [wing(u*(1-f)+center[0]*f, v*(1-f)+center[1]*f) for u,v in edge]
                color = blend((109, 81, 181) if lower else (31, 144, 158),
                              (246, 200, 255) if lower else (196, 255, 239), f**.6)
                draw.polygon(points, color)
            draw.line([wing(*p) for p in edge], "#e4fff9", 4)
            for control in (left, right):
                vein = curve(root, center, control[1], tip)
                draw.line([wing(*p) for p in vein], "#edfff2", 2)
            for u,v,r in ([(32,22,3),(21,18,1.6)] if lower else [(47,-34,4),(37,-29,2),(31,-24,1)]):
                x,y = wing(u,v)
                draw.ellipse((x-r*3,y-r*4,x+r*3,y+r*4), "#fff8ca")

    # Lantern tail, leaf collar, velvet face and curled pollen antennae.
    for sign in (-1, 1):
        curl = curve((5,-21), (8,-42), (24,-42+3*sin(t)), (20,-31))
        draw.line([project(sign*x,y,0) for x,y in curl], "#e9bc60", 6)
        oval(20*sign,-31,0,2.5,2.5,"#fff2ad")
    for i in range(48):
        f = i/48
        oval(-6*sin(t)*(1-f), 21+f*4, 0, (13+sin(3*t))*(1-f), 18*(1-f),
             blend((229, 111, 34), (255, 255, 198), min(1,f*2)))
    for sign in (-1,1):
        petals = list(curve((0,6),(5,4),(22,8),(20,23))) + list(curve((20,23),(8,23),(1,15),(0,6)))
        draw.polygon([project(sign*x,y,4) for x,y in petals], "#208974")
        draw.line([project(sign*x,y,5) for x,y in petals], "#a2f5c1", 3)
    for i in range(50):
        f = i/50
        oval(-4*f,-6-6*f,0,21*(1-f),20*(1-f),blend((18,36,65),(52,135,135),f))
    for sign in (-1,1):
        h = max(.6, 4.4-max(0,cos(t-2)-.988)*365)
        oval(sign*7,-5,14,2.6,h,"#fff5bc")
        oval(sign*11,1,12,2.6,1.1,"#efa5a0")
    draw.line([project(x,y,15) for x,y in curve((-2,1),(-1,3),(1,3),(2,1))], "#ffebb2", 4)
    x,y = project(0,-16,12)
    star(x/SCALE,y/SCALE,4,"#f9d57a")
    return im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    atlas = Image.new("RGBA", (SIZE*12, SIZE*10))
    preview = []
    for i in range(COUNT):
        sprite = frame(i)
        atlas.paste(sprite, ((i%12)*SIZE, (i//12)*SIZE))
        bg = Image.new("RGB", sprite.size, "#10162f")
        bg.paste(sprite, mask=sprite.getchannel("A"))
        preview.append(bg)
    # Windows Tk uses a binary chroma key. Avoid a colored fringe at the edges.
    atlas.putalpha(atlas.getchannel("A").point(lambda a: 255 if a >= 105 else 0))
    atlas.save(HERE / "companion.png")
    preview[0].save(HERE / "companion.gif", save_all=True, append_images=preview[1:],
                    duration=40, loop=0, disposal=2)
