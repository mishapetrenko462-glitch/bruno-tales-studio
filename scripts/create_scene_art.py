#!/usr/bin/env python3
"""Create forest backgrounds and composite the exact approved Bruno reference cutout."""
import argparse, json, math, random, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H=1080,1920
PALETTES=[
 ((183,218,156),(48,119,76),(27,71,52),(255,224,145)),
 ((207,219,162),(65,130,78),(31,82,57),(255,216,128)),
 ((172,215,190),(53,123,97),(26,74,63),(255,231,165)),
 ((198,221,167),(77,137,79),(32,82,55),(255,221,145)),
 ((183,214,177),(60,122,80),(26,72,54),(255,228,167))
]

def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"):
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()

def forest(scene,index,seed):
    rng=random.Random(seed+index*127)
    words=(scene.get("title","")+" "+scene.get("visual_prompt","")+" "+scene.get("narration","")).lower()
    top,mid,deep,sun=PALETTES[(index-1)%len(PALETTES)]
    if any(w in words for w in ("stream","river","water","pond")): deep=(32,83,82)
    img=Image.new("RGBA",(W,H),(*top,255))
    # Distant forest haze.
    layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer)
    d.ellipse((-260,350,620,1280),fill=(*mid,150))
    d.ellipse((360,250,1340,1260),fill=(*mid,145))
    d.ellipse((-170,730,510,1500),fill=(*deep,170))
    d.ellipse((670,680,1300,1450),fill=(*deep,170))
    img=Image.alpha_composite(img,layer.filter(ImageFilter.GaussianBlur(24)))
    # Gentle sun glow.
    glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse((270,-120,880,540),fill=(*sun,145))
    img=Image.alpha_composite(img,glow.filter(ImageFilter.GaussianBlur(105)))
    # Vertical tree trunks and branches.
    trees=Image.new("RGBA",(W,H),(0,0,0,0)); td=ImageDraw.Draw(trees)
    for x,tw in [(-35,120),(145,68),(320,48),(735,58),(920,112),(1050,76)]:
        td.polygon([(x,0),(x+tw,0),(x+tw*.78,H),(x-22,H)],fill=(73,77,43,190))
        td.line((x+tw*.25,0,x+tw*.18,H),fill=(191,167,108,80),width=max(4,tw//18))
        td.line((x+tw*.55,260,x+tw*1.7,100),fill=(67,82,48,180),width=max(6,tw//10))
    img=Image.alpha_composite(img,trees.filter(ImageFilter.GaussianBlur(2)))
    # Canopy.
    canopy=Image.new("RGBA",(W,H),(0,0,0,0)); cd=ImageDraw.Draw(canopy)
    for _ in range(125):
        x=rng.randint(-80,W+80); y=rng.randint(-50,460); rx=rng.randint(35,110); ry=rng.randint(26,80)
        c=rng.choice([(37,112,65,155),(70,146,78,175),(111,161,87,145),(45,126,76,165)])
        cd.ellipse((x-rx,y-ry,x+rx,y+ry),fill=c)
    img=Image.alpha_composite(img,canopy.filter(ImageFilter.GaussianBlur(13)))
    # Forest floor, winding path, and optional water.
    floor=Image.new("RGBA",(W,H),(0,0,0,0)); fd=ImageDraw.Draw(floor)
    fd.polygon([(0,1100),(W,1080),(W,H),(0,H)],fill=(*deep,245))
    fd.polygon([(W*.40,940),(W*.61,940),(W*.89,H),(W*.11,H)],fill=(164,147,98,220))
    if any(w in words for w in ("stream","river","water","pond")):
        fd.polygon([(0,1110),(W*.18,1060),(W*.39,H),(0,H)],fill=(61,139,150,210))
        for y in range(1180,H,105): fd.arc((20,y,390,y+85),0,180,fill=(208,239,217,120),width=5)
    img=Image.alpha_composite(img,floor)
    # Edge foliage and flowers frame Bruno without covering his silhouette.
    plants=Image.new("RGBA",(W,H),(0,0,0,0)); pd=ImageDraw.Draw(plants)
    for side in (0,1):
        for _ in range(34):
            x=rng.randint(0,200) if side==0 else rng.randint(W-200,W)
            y=rng.randint(800,1730); r=rng.randint(18,60)
            pd.ellipse((x-r,y-r*.35,x+r,y+r*.35),fill=rng.choice([(44,121,67,220),(69,148,82,210),(35,101,64,225)]))
        for _ in range(8):
            x=rng.randint(20,170) if side==0 else rng.randint(W-170,W-20)
            y=rng.randint(1200,1810); r=rng.randint(10,22)
            color=rng.choice([(249,150,163,235),(255,208,122,235),(220,185,237,235)])
            for ang in range(0,360,72):
                a=math.radians(ang); xx=x+math.cos(a)*r*1.4; yy=y+math.sin(a)*r*1.4
                pd.ellipse((xx-r*.7,yy-r*.7,xx+r*.7,yy+r*.7),fill=color)
            pd.ellipse((x-r*.4,y-r*.4,x+r*.4,y+r*.4),fill=(255,225,139,255))
    img=Image.alpha_composite(img,plants.filter(ImageFilter.GaussianBlur(1)))
    # Magic motes for story scenes about glowing trees, secrets, or wonder.
    if any(w in words for w in ("willow","maple","glow","whisper","magic","secret")):
        motes=Image.new("RGBA",(W,H),(0,0,0,0)); md=ImageDraw.Draw(motes)
        for _ in range(42):
            x=rng.randint(130,W-130); y=rng.randint(260,1140); r=rng.randint(3,9)
            md.ellipse((x-r,y-r,x+r,y+r),fill=(255,240,172,rng.randint(80,180)))
        img=Image.alpha_composite(img,motes.filter(ImageFilter.GaussianBlur(7)))
    return img

def main():
    p=argparse.ArgumentParser()
    p.add_argument("episode"); p.add_argument("--character-cutout",required=True); p.add_argument("--output",required=True); p.add_argument("--seed",type=int,default=2026)
    a=p.parse_args()
    ep=json.loads(Path(a.episode).read_text(encoding="utf-8"))
    with Image.open(a.character_cutout) as im: bear=im.convert("RGBA")
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    bh=1370; bear=bear.resize((int(bear.width*bh/bear.height),bh),Image.Resampling.LANCZOS)
    for i,scene in enumerate(ep["scenes"],1):
        img=forest(scene,i,a.seed)
        dxdy=[(-18,0),(16,7),(-5,-6),(22,3),(-13,10)][(i-1)%5]
        img.alpha_composite(bear,((W-bear.width)//2+dxdy[0],260+dxdy[1]))
        d=ImageDraw.Draw(img)
        d.rounded_rectangle((50,55,W-50,205),radius=34,fill=(12,42,30,182),outline=(241,222,174,130),width=2)
        d.multiline_text((W//2,130),textwrap.fill(scene.get("title",f"Scene {i}"),width=27),font=font(43),fill=(255,250,232),anchor="mm",align="center",spacing=4)
        caption=textwrap.fill(scene.get("narration",""),width=50)
        d.rounded_rectangle((45,1630,W-45,1880),radius=30,fill=(8,34,26,225),outline=(237,221,180,145),width=2)
        d.multiline_text((W//2,1755),caption,font=font(28),fill=(255,250,236),anchor="mm",align="center",spacing=8)
        target=out/f"{scene['id']}.png"
        img.convert("RGB").save(target,quality=94)
        print(f"Created reference-based scene: {target}")
    print(f"Created {len(ep['scenes'])} scene plates with the same Bruno cutout.")

if __name__=="__main__": main()
