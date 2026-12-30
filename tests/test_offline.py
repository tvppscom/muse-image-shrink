#!/usr/bin/env python3
"""Offline self-check: no network, no account, no paid service."""
import importlib.util, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(name, rel):
    spec=importlib.util.spec_from_file_location(name, ROOT/rel)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
def skill_text(): return (ROOT/"SKILL.md").read_text(encoding="utf-8")
def check_frontmatter():
    text=skill_text(); assert text.startswith("---\n"), "missing frontmatter"
    assert f"name: {ROOT.name}" in text.split("---",2)[1], "name mismatch"
    assert "description:" in text.split("---",2)[1], "missing description"

import json, tempfile
from PIL import Image
def main():
    check_frontmatter(); m=load("imgshrink","scripts/imgshrink.py")
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); src=td/"in"; src.mkdir(); out=td/"out"
        Image.new("RGB",(800,600),(200,30,30)).save(src/"a.jpg",quality=95)
        Image.new("RGBA",(400,300),(0,0,255,128)).save(src/"b.png")
        args=m.build_parser().parse_args([str(src),"--out-dir",str(out),"--max-width","200","--max-height","200","--target-kb","30","--format","webp"])
        files=m.collect_inputs(args.paths,args.recursive); assert len(files)==2
        results=[m.shrink_one(f,args) for f in files]
        assert all(Path(r["output"]).exists() and max(r["after_size"])<=200 for r in results)
        again=m.shrink_one(files[0],args); assert again["output"]!=results[0]["output"], "must not overwrite"
    print("image-shrink offline ok")
if __name__=="__main__": main()
