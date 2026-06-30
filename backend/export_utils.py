import os, json, zipfile, shutil
from typing import List, Dict, Any

def export_as_json(questions, output_path):
    with open(output_path, "w", encoding="utf-8") as f: json.dump(questions, f, ensure_ascii=False, indent=2)
    return output_path

def export_as_csv(questions, output_path):
    import csv
    fn = ["id","content","type","subject","difficulty","options","answer","explanation","tags"]
    with open(output_path,"w",encoding="utf-8-sig",newline="") as f:
        w = csv.DictWriter(f,fieldnames=fn); w.writeheader()
        for q in questions:
            r = {k:q.get(k,"") for k in fn}
            if isinstance(r["options"],list): r["options"]="; ".join(r["options"])
            if isinstance(r["tags"],list): r["tags"]="; ".join(r["tags"])
            w.writerow(r)
    return output_path

def export_as_txt(questions, output_path):
    lines = []
    for i,q in enumerate(questions,1):
        lines.append(f"{'='*60}\n\u7b2c {i} \u9898 [{q.get('type','')}] [{q.get('subject','')}] [{q.get('difficulty','')}]\n{'='*60}\n{q.get('content','')}")
        for o in (q.get("options")or[]): lines.append(f"  {o}")
        if q.get("answer"): lines.append(f"\u7b54\u6848\uff1a{q['answer']}")
        if q.get("explanation"): lines.append(f"\u89e3\u6790\uff1a{q['explanation']}")
        lines.append("")
    with open(output_path,"w",encoding="utf-8") as f: f.write("\n".join(lines))
    return output_path

def export_as_zip(questions, image_paths=None, audio_paths=None, output_path=None):
    if output_path is None: output_path="questions_export.zip"
    with zipfile.ZipFile(output_path,"w",zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("questions.json",json.dumps(questions,ensure_ascii=False,indent=2))
        if image_paths:
            for p in image_paths:
                if os.path.exists(p): zf.write(p,f"images/{os.path.basename(p)}")
        if audio_paths:
            for p in audio_paths:
                if os.path.exists(p): zf.write(p,f"audio/{os.path.basename(p)}")
    return output_path

EXPORT_FORMATS = {"json":export_as_json,"csv":export_as_csv,"txt":export_as_txt,"zip":export_as_zip}

def export_as_docx(questions, output_path):
    raise Exception("\u8bf7\u5b89\u88c5 python-docx")

def export_as_mp3_zip(questions, output_path):
    tmp = os.path.join(os.path.dirname(output_path),"_mp3tmp")
    os.makedirs(tmp,exist_ok=True)
    for q in questions:
        ap = q.get("audio_path","")
        if ap and os.path.exists(ap):
            c = q.get("content","audio")[:30]
            s = "".join(x for x in c if x.isalnum()or x in" _-").strip()or"audio"
            shutil.copy2(ap,os.path.join(tmp,f"{s}{os.path.splitext(ap)[1]or'.mp3'}"))
    if not os.listdir(tmp): raise Exception("\u6ca1\u6709\u53ef\u5bfc\u51fa\u7684\u914d\u97f3")
    names = os.listdir(tmp)
    if len(names)==1 and len(questions)==1:
        dst = os.path.join(os.path.dirname(output_path),names[0])
        shutil.move(os.path.join(tmp,names[0]),dst); os.rmdir(tmp); return dst
    with zipfile.ZipFile(output_path,"w",zipfile.ZIP_DEFLATED) as z:
        for f in names: z.write(os.path.join(tmp,f),f)
    zpath = output_path.replace(".mp3",".zip")
    import shutil
    shutil.move(output_path,zpath)
    shutil.rmtree(tmp,ignore_errors=True)
    return zpath

def export_as_mp4(questions, output_path):
    tmp = os.path.join(os.path.dirname(output_path),"_mp4tmp")
    os.makedirs(tmp,exist_ok=True)
    for q in questions:
        vp = q.get("video_path","")
        if vp and os.path.exists(vp):
            c = q.get("content","video")[:40]
            s = "".join(x for x in c if x.isalnum()or x in" _-").strip()or"video"
            shutil.copy2(vp,os.path.join(tmp,f"{s}{os.path.splitext(vp)[1]or'.mp4'}"))
    if not os.listdir(tmp): raise Exception("\u6ca1\u6709\u53ef\u5bfc\u51fa\u7684\u89c6\u9891")
    names = os.listdir(tmp)
    if len(names)==1 and len(questions)==1:
        dst = os.path.join(os.path.dirname(output_path),names[0])
        shutil.move(os.path.join(tmp,names[0]),dst); os.rmdir(tmp); return dst
    zpath = output_path.replace(".mp4",".zip")
    with zipfile.ZipFile(zpath,"w",zipfile.ZIP_DEFLATED) as z:
        for f in names: z.write(os.path.join(tmp,f),f)
    shutil.rmtree(tmp,ignore_errors=True)
    return zpath

EXPORT_FORMATS["docx"] = export_as_docx
EXPORT_FORMATS["mp3"] = export_as_mp3_zip
EXPORT_FORMATS["mp4"] = export_as_mp4

def export_questions(questions, format, output_path, **kwargs):
    f = EXPORT_FORMATS.get(format.lower())
    if f is None: raise ValueError(f"\u4e0d\u652f\u6301\u7684\u683c\u5f0f: {format}")
    if format=="zip": return f(questions,kwargs.get("image_paths"),kwargs.get("audio_paths"),output_path)
    return f(questions, output_path)
