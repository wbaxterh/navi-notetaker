"""Render the companion's feather fans, glowing core and dust trail."""
from math import cos, sin, tau
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
S = 3
SIZE = 180
COUNT = 120
rng = Random(17)
sparkles = [(rng.random(), rng.uniform(-35, 35), rng.uniform(1, 3.6)) for _ in range(24)]


def frame(i):
    t = tau*i/COUNT
    x = 90 + 3*sin(t)
    y = 83 + 6*cos(2*t)
    canvas = Image.new("RGBA", (SIZE*S, SIZE*S))

    def point(a, b):
        return (x+a)*S, (y+b)*S

    def spark(draw, a, b, size, color):
        draw.polygon([point(a + size*cos(j*tau/8)*(1 if j%2 == 0 else .27),
                            b + size*sin(j*tau/8)*(1.2 if j%2 == 0 else .27))
                      for j in range(8)], color)

    draw = ImageDraw.Draw(canvas)
    for j, (offset, drift, radius) in enumerate(sparkles):
        age = (offset + 2*i/COUNT) % 1
        spark(draw, drift + 6*sin(t+j+age*4), 23+age*60, radius*(1-age*.5),
              (162, 230, 255, int(240*sin(age*tau/2))))

    # Each fan has its own hinge and five overlapping, curved flight feathers.
    for side in (-1, 1):
        for j in range(4, -1, -1):
            beat = 3*t - .13*j
            lift = .29 + .31*cos(beat) - .15*j
            fold = .37 + .35*sin(beat) + side*.2*sin(t)
            length = 69 - 7*j

            def feather(u, w):
                along = u*length
                bend = -10*sin(u*3.14159) + 6*(j-2)*u + w
                z = along*sin(fold) + 10*j/4
                perspective = 230/(230+z)
                return point(side*(15 + perspective*(along*cos(lift)*cos(fold)+bend*sin(lift))),
                             (bend*cos(lift)-along*sin(lift))*perspective)

            layer = Image.new("RGBA", canvas.size)
            pen = ImageDraw.Draw(layer)
            for k in range(14):
                f = 1-k/14
                edge = [feather(n/36, sign*f*(10-j*.65)*sin(n*tau/72)**.72)
                        for sign in (-1, 1) for n in (range(37) if sign == 1 else range(36,-1,-1))]
                pen.polygon(edge, (int(248-95*f), int(254-32*f), 255, int(188-76*f)))
                if not k:
                    pen.line(edge, (231, 252, 255, 225), S, joint="curve")
            pen.line([feather(n/36, 0) for n in range(5,35)], (255,255,255,185), 2)
            canvas.alpha_composite(layer)

    orb = Image.new("RGBA", canvas.size)
    pen = ImageDraw.Draw(orb)
    radius, glow = 22, 20
    for k in range((radius+glow)*S, 0, -1):
        r = k/S
        if r > radius:
            opacity = (1-(r-radius)/glow)**2
            color = (68, 188, 255, int(200*opacity))
        else:
            f = max(0, (r/radius-.25)/.75)**1.6
            color = (round(255-133*f), round(255-43*f), 255, 255)
        pen.ellipse([point(-r,-r),point(r,r)], color)
    canvas.alpha_composite(orb)
    return canvas.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    atlas = Image.new("RGBA", (12*SIZE, 10*SIZE))
    frames = []
    for i in range(COUNT):
        image = frame(i)
        atlas.paste(image, ((i%12)*SIZE, (i//12)*SIZE))
        bg = Image.new("RGB", image.size, "#10162f")
        bg.paste(image, mask=image.getchannel("A"))
        frames.append(bg)
    atlas.save(ROOT / "planet.png")
    frames[0].save(ROOT / "planet.gif", save_all=True, append_images=frames[1:], duration=40, loop=0)
