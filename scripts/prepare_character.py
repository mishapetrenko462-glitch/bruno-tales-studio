#!/usr/bin/env python3
"""Extract the approved Bruno character from the reference image with rembg/U2-Net."""
import argparse
import sys
from pathlib import Path
from PIL import Image
from rembg import new_session, remove

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",default="assets/characters/bruno_reference.webp")
    parser.add_argument("--output",default="output/character/bruno_cutout.png")
    parser.add_argument("--model",default="u2net")
    args=parser.parse_args()
    src=Path(args.input)
    if not src.is_file():
        raise FileNotFoundError(f"Missing approved Bruno reference: {src}")
    with Image.open(src) as im:
        im=im.convert("RGB")
        w,h=im.size
        # Focus on the central bear and crop away most unrelated birds and flowers.
        crop=im.crop((int(w*.22),int(h*.22),int(w*.80),h))
        session=new_session(args.model)
        cutout=remove(crop,session=session).convert("RGBA")
    alpha=cutout.getchannel("A").point(lambda v: 0 if v<16 else v)
    cutout.putalpha(alpha)
    bbox=cutout.getbbox()
    if not bbox:
        raise RuntimeError("U2-Net did not detect Bruno in the reference image")
    cutout=cutout.crop(bbox)
    px=max(14,int(cutout.width*.035)); py=max(14,int(cutout.height*.025))
    canvas=Image.new("RGBA",(cutout.width+2*px,cutout.height+2*py),(0,0,0,0))
    canvas.alpha_composite(cutout,(px,py))
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    canvas.save(out,optimize=True)
    print(f"Bruno cutout ready: {out} ({canvas.width}x{canvas.height})")

if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(f"ERROR: Bruno extraction failed: {exc}",file=sys.stderr)
        raise
