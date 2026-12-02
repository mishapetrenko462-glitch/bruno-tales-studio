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
    parser.add_argument("--model",default="isnet-general-use")
    args=parser.parse_args()
    src=Path(args.input)
    if not src.is_file():
        raise FileNotFoundError(f"Missing approved Bruno reference: {src}")
    with Image.open(src) as im:
        # Use the entire approved portrait. Cropping here can remove Bruno's ears and head.
        source=im.convert("RGB")
        session=new_session(args.model)
        cutout=remove(source,session=session).convert("RGBA")
    alpha=cutout.getchannel("A").point(lambda v: 0 if v<20 else v)
    cutout.putalpha(alpha)
    # Trim using the alpha channel specifically, not hidden RGB values in transparent pixels.
    bbox=alpha.getbbox()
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
