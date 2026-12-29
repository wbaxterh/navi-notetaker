"""Regenerate the PokeDocs and GitHub masthead with the bundled typeface."""
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
rng = Random(48)
paper, ink, jade = "#f9f3df", "#103c34", "#237865"
image = Image.new("RGB", (1800, 630), paper)
draw = ImageDraw.Draw(image)
draw.ellipse((188, 63, 690, 565), fill="#e3ac45")
draw.ellipse((224, 99, 654, 529), fill="#f6d481")
draw.ellipse((385, 186, 493, 294), fill=paper, outline=ink, width=8)
for side in (-1, 1):
    for i in range(4):
        x, y = 439 + side*48, 234 + i*7
        dx, dy = side*(136-i*18), -94+44*i
        draw.polygon([(x,y),(x+dx*.4,y+dy*.65-23),(x+dx,y+dy),
                      (x+dx*.72,y+dy*.54+13),(x,y+12)], fill=ink)
        draw.line([(x+side*9,y+1),(x+dx*.73,y+dy*.83)], fill=paper, width=4)

def pine(x, y, height, color):
    draw.line((x,y,x,y-height),fill=color,width=max(3,int(height*.034)))
    for i in range(11):
        width=(i+2)*height*.014
        top=y-height+height*i*.075
        for side in (-1,1):
            tip=x+side*width*rng.uniform(.74,1.12)
            draw.polygon([(x,top),(tip,top+height*.16),(x,top+height*.12)],fill=color)

for layer,color in enumerate([jade,ink]):
    for x in range(148,730,6):
        a=abs((x-439)/300)
        y=565-165*a**2
        h=(206-82*layer)*(1-a*.6)+rng.uniform(0,15)
        draw.line((x,y-h,x,y),fill=color,width=8)
        if rng.random()<.38:
            pine(x,y-h+30,45+145*a*rng.random(),color)
for x,h in [(180,246),(266,345),(623,285),(688,204)]:
    pine(x,457,h,ink)
for x,y in [(337,96),(439,142),(525,110),(341,305),(544,307)]:
    draw.polygon([(x,y-20),(x+4,y-4),(x+15,y),(x+4,y+4),(x,y+20),(x-4,y+4),(x-15,y),(x-4,y-4)],fill=ink)
font = root/"CinzelDecorative-Bold.ttf"
draw.text((1220,270),"Navi",anchor="mm",font=ImageFont.truetype(font,304),fill=ink)
draw.text((1220,463),"N O T E T A K E R",anchor="mm",font=ImageFont.truetype(font,71),fill=jade)
random = np.random.default_rng(47)
pixels=np.asarray(image)
y,x=np.indices(pixels.shape[:2])
def offset():
    return random.normal(0,1.25,x.shape).astype(int)
grain=random.normal(0,6,(*x.shape,1))
grain+=random.binomial(1,.019,grain.shape)*random.uniform(0,150,grain.shape)
print_image=pixels[(y+offset())%630,(x+offset())%1800]+grain
Image.fromarray(print_image.clip(0,255).astype("uint8")).save(root/"website/static/img/navi-print.jpg",quality=92)
