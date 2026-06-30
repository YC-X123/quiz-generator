import os, json, shutil, socket, sys
_lib = os.path.join(os.path.dirname(__file__), "lib")
if os.path.isdir(_lib): sys.path.insert(0, _lib)
import uvicorn
from typing import List, Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from models import init_full_db, get_db, Question
from schemas import QuestionCreate, QuestionUpdate, QuestionGenerateRequest, PaginatedResponse, BatchComposeRequest
from auth_router import router as auth_router
from question_gen import generate_questions, get_prompt_options
from image_utils import compose_question_on_image, compose_multiple_questions, create_question_card
from audio_utils import generate_question_audio, generate_batch_audio_sync
from export_utils import export_questions, EXPORT_FORMATS
from video_utils import create_question_video, batch_create_videos

app = FastAPI(title="AI \u9898\u76ee\u751f\u6210\u5668", version="1.0.0")

app.include_router(auth_router)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
EXPORT_DIR = os.path.join(DATA_DIR, "exports")
AUDIO_DIR = os.path.join(DATA_DIR, "audio")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
for d in [UPLOAD_DIR, EXPORT_DIR, AUDIO_DIR]: os.makedirs(d, exist_ok=True)
EXPORT_FORMATS.setdefault("docx", lambda q,p: (_ for _ in ()).throw(Exception("not installed")))
EXPORT_FORMATS.setdefault("mp3", lambda q,p: (_ for _ in ()).throw(Exception("not available")))

def question_to_dict(q):
    return {"id":q.id,"content":q.content,"type":q.type,"subject":q.subject,"difficulty":q.difficulty,"options":q.options or [],"answer":q.answer,"explanation":q.explanation,"tags":q.tags or [],"prompt_options":q.prompt_options or {},"created_at":q.created_at.isoformat()if q.created_at else "","updated_at":q.updated_at.isoformat()if q.updated_at else "","image_count":q.image_count,"audio_path":q.audio_path,"video_path":q.video_path or "","compose_status":q.compose_status or "none","education_level":q.education_level or ""}

@app.get("/api/prompt-options")
def api_prompt_options(): return get_prompt_options()

@app.post("/api/questions/generate")
def api_generate(req: QuestionGenerateRequest):
    try: return {"questions": generate_questions(subject=req.subject,difficulty=req.difficulty,question_type=req.question_type,count=req.count,tags=req.tags,additional_instructions=req.additional_instructions,education_level=req.education_level,answer=req.answer or ''),"total":req.count}
    except Exception as e: raise HTTPException(500,detail=str(e))

@app.post("/api/questions")
def api_create_question(q: QuestionCreate):
    db = next(get_db())
    try:
        question = Question(content=q.content,type=q.type,subject=q.subject,difficulty=q.difficulty,options=q.options,answer=q.answer,explanation=q.explanation,tags=q.tags,prompt_options=q.prompt_options,education_level=q.education_level)
        db.add(question); db.commit(); db.refresh(question); return question_to_dict(question)
    except Exception as e: db.rollback(); raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.get("/api/questions")
def api_list_questions(page:int=Query(1),page_size:int=Query(20),search:str=Query(""),subject:str=Query(""),q_type:str=Query(""),difficulty:str=Query("")):
    db = next(get_db())
    try:
        query = db.query(Question)
        if search: query = query.filter(Question.content.contains(search))
        if subject: query = query.filter(Question.subject == subject)
        if q_type: query = query.filter(Question.type == q_type)
        if difficulty: query = query.filter(Question.difficulty == difficulty)
        total = query.count()
        items = query.order_by(Question.id.desc()).offset((page-1)*page_size).limit(page_size).all()
        return {"items":[question_to_dict(q)for q in items],"total":total,"page":page,"page_size":page_size,"total_pages":max(1,(total+page_size-1)//page_size)}
    finally: db.close()

@app.post("/api/questions/batch")
def api_batch_create(questions: List[QuestionCreate]):
    db = next(get_db())
    try:
        created = []
        for q in questions:
            question = Question(content=q.content,type=q.type,subject=q.subject,difficulty=q.difficulty,options=q.options,answer=q.answer,explanation=q.explanation,tags=q.tags,prompt_options=q.prompt_options,education_level=q.education_level)
            db.add(question); db.flush(); created.append(question_to_dict(question))
        db.commit(); return {"questions":created,"total":len(created)}
    except Exception as e: db.rollback(); raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.get("/api/questions/{question_id}")
def api_get_question(question_id:int):
    db = next(get_db())
    try:
        q = db.query(Question).filter(Question.id==question_id).first()
        if not q: raise HTTPException(404,detail="not found")
        return question_to_dict(q)
    finally: db.close()

@app.put("/api/questions/{question_id}")
def api_update_question(question_id:int,q_update:QuestionUpdate):
    db = next(get_db())
    try:
        q = db.query(Question).filter(Question.id==question_id).first()
        if not q: raise HTTPException(404,detail="not found")
        for k,v in q_update.model_dump(exclude_unset=True).items(): setattr(q,k,v)
        db.commit(); db.refresh(q); return question_to_dict(q)
    except Exception as e: db.rollback(); raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.delete("/api/questions/{question_id}")
def api_delete_question(question_id:int):
    db = next(get_db())
    try:
        q = db.query(Question).filter(Question.id==question_id).first()
        if not q: raise HTTPException(404,detail="not found")
        db.delete(q); db.commit(); return {"message":"deleted"}
    except Exception as e: db.rollback(); raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.post("/api/upload/image")
async def api_upload_image(file:UploadFile=File(...)):
    ext = os.path.splitext(file.filename)[1] if file.filename else ".jpg"
    filename = f"upload_{len(os.listdir(UPLOAD_DIR))+1}{ext}"
    with open(os.path.join(UPLOAD_DIR,filename),"wb") as f: f.write(await file.read())
    return {"filename":filename,"path":os.path.join(UPLOAD_DIR,filename),"url":f"/data/uploads/{filename}"}

@app.post("/api/compose")
def api_compose(question_ids:str=Form(...),image_path:Optional[str]=Form(""),style:str=Form("default"),with_audio:bool=Form(True),use_card:bool=Form(False),bg_color:str=Form("#1a1a2e")):
    db = next(get_db())
    try:
        ids = [int(x.strip())for x in question_ids.split(",")if x.strip()]
        questions = db.query(Question).filter(Question.id.in_(ids)).all()
        if not questions: raise HTTPException(404,detail="not found")
        q_dicts = [question_to_dict(q) for q in questions]
        out_dir = os.path.join(EXPORT_DIR,f"compose_{ids[0]}")
        os.makedirs(out_dir,exist_ok=True)
        if use_card or not image_path or not os.path.exists(image_path):
            image_outputs = [create_question_card(q,out_dir,style,bg_color)for q in q_dicts]
        else: image_outputs = compose_multiple_questions(image_path,q_dicts,out_dir,style)
        for q in questions: q.image_count = (q.image_count or 0)+1
        db.commit()
        result = {"images":image_outputs,"image_urls":[f"/data/exports/{os.path.basename(os.path.dirname(p))}/{os.path.basename(p)}"for p in image_outputs]}
        if with_audio:
            try:
                aps = generate_batch_audio_sync(q_dicts,os.path.join(out_dir,"audio"))
                result["audio"]=aps; result["audio_urls"]=[f"/data/exports/{os.path.basename(out_dir)}/audio/{os.path.basename(p)}"for p in aps]
                for q,ap in zip(questions,aps): q.audio_path=ap
                db.commit()
            except Exception as e: result["audio_error"]=str(e)
        return result
    except HTTPException: raise
    except Exception as e: raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.post("/api/compose/batch")
def api_batch_compose(req:BatchComposeRequest):
    db = next(get_db())
    try:
        ids = [int(x)for x in req.question_ids]
        questions = db.query(Question).filter(Question.id.in_(ids)).all()
        if not questions: raise HTTPException(404,detail="not found")
        q_dicts = [question_to_dict(q)for q in questions]
        out_dir = os.path.join(EXPORT_DIR,f"batch_{ids[0]}")
        os.makedirs(out_dir,exist_ok=True)
        v_paths = batch_create_videos(q_dicts,req.image_path,out_dir,req.style)
        for q,vp in zip(questions,v_paths): q.video_path=vp; q.compose_status="video"
        db.commit()
        urls = [f"/data/exports/{os.path.basename(out_dir)}/{os.path.basename(p)}"for p in v_paths]
        return {"videos":v_paths,"video_urls":urls,"total":len(v_paths)}
    except Exception as e: raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.post("/api/audio/generate")
def api_generate_audio(question_id:int=Form(...),voice:str=Form("zh-CN-XiaoxiaoNeural")):
    import asyncio
    db = next(get_db())
    try:
        q = db.query(Question).filter(Question.id==question_id).first()
        if not q: raise HTTPException(404,detail="not found")
        audio_path = os.path.join(AUDIO_DIR,f"audio_{question_id}.mp3")
        asyncio.run(generate_question_audio(question_to_dict(q),audio_path,voice))
        q.audio_path = audio_path; db.commit()
        return {"audio_path":audio_path,"url":f"/data/audio/audio_{question_id}.mp3"}
    except Exception as e: raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.post("/api/export")
def api_export(question_ids:str=Form(...),format:str=Form("json"),include_images:bool=Form(False),include_audio:bool=Form(False)):
    db = next(get_db())
    try:
        ids = [int(x.strip())for x in question_ids.split(",")if x.strip()]
        questions = db.query(Question).filter(Question.id.in_(ids)).all()
        if not questions: raise HTTPException(404,detail="not found")
        q_dicts = [question_to_dict(q)for q in questions]
        out_path = os.path.join(EXPORT_DIR,f"export_{ids[0]}.{format}")
        kwargs = {}
        if include_images: kwargs["image_paths"]=[]
        if include_audio: kwargs["audio_paths"]=[q.audio_path for q in questions if q.audio_path]
        result_path=export_questions(q_dicts,format,out_path,**kwargs);return {"path":result_path,"url":f"/data/exports/{os.path.basename(result_path)}"}
    except Exception as e: raise HTTPException(500,detail=str(e))
    finally: db.close()

@app.get("/api/export/formats")
def api_export_formats(): return {"formats":[f for f in EXPORT_FORMATS if f in ["docx","mp3","mp4"]]}

@app.get("/api/video/{question_id}")
def api_video(question_id:int):
    db = next(get_db())
    try:
        q = db.query(Question).filter(Question.id==question_id).first()
        if not q or not q.video_path or not os.path.exists(q.video_path): return {"error":"not found"}
        return FileResponse(q.video_path,media_type="video/mp4")
    finally: db.close()

app.mount("/data",StaticFiles(directory=DATA_DIR,html=True),name="data")
app.mount("/",StaticFiles(directory=FRONTEND_DIR,html=True),name="frontend")
print("="*50+"\n  AI \u9898\u76ee\u751f\u6210\u5668\u5df2\u542f\u52a8!"+"\n"+"="*50)

if __name__ == "__main__":
    init_full_db()
    port = 8540
    for p in [8540] + list(range(8000, 8555)):
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_STREAM)as s:
                s.bind(("0.0.0.0",p)); s.listen(1); port=p; break
        except: continue
    print(f"  \u8bbf\u95ee\u5730\u5740: http://localhost:{port}")
    print("="*50)
    uvicorn.run(app,host="0.0.0.0",port=port)






