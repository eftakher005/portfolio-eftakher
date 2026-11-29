import os,sqlite3,secrets,uuid,mimetypes,re,smtplib,ssl,logging
from email.message import EmailMessage
from pathlib import Path
from fastapi import FastAPI,UploadFile,File,Form,Header,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
BASE=Path(__file__).resolve().parent; UP=BASE/"uploads"; IMG=UP/"projects"; CV=UP/"resume"
IMG.mkdir(parents=True,exist_ok=True);CV.mkdir(parents=True,exist_ok=True)
DB=BASE/"portfolio.db"; PASSWORD=os.getenv("ADMIN_PASSWORD","change-this-admin-password")
app=FastAPI(title="Eftakher Portfolio Backend")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])
def conn():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
with conn() as c:
 c.execute("CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,role TEXT,rating INTEGER NOT NULL,review TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
 c.execute("CREATE TABLE IF NOT EXISTS screenshots(id INTEGER PRIMARY KEY AUTOINCREMENT,project TEXT NOT NULL,filename TEXT NOT NULL,caption TEXT,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
def auth(k):
 if not k or not secrets.compare_digest(k,PASSWORD):raise HTTPException(401,"Invalid admin password")
@app.get("/",include_in_schema=False)
def home():return FileResponse(BASE/"index.html")
@app.get("/resume",include_in_schema=False)
def resume():
 fs=sorted(CV.glob("*.pdf"),key=lambda x:x.stat().st_mtime,reverse=True)
 if not fs:raise HTTPException(404,"No CV uploaded yet")
 return FileResponse(fs[0],filename="Eftakher_Rasul_Resume.pdf",media_type="application/pdf")
@app.post("/api/contact")
def send_contact_message(name:str=Form(...),email:str=Form(...),message:str=Form(...)):
 name=name.strip();sender=email.strip();message=message.strip()
 if not name or len(name)>120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",sender) or len(sender)>254 or not message or len(message)>5000:
  raise HTTPException(400,"Please provide a name, valid email address, and message under 5000 characters.")
 username=os.getenv("SMTP_USERNAME","aicourse005@gmail.com").strip();password="".join(os.getenv("SMTP_PASSWORD","").split())
 recipient=os.getenv("CONTACT_EMAIL","aicourse005@gmail.com").strip()
 host=os.getenv("SMTP_HOST","smtp.gmail.com").strip()
 try:port=int(os.getenv("SMTP_PORT","587"))
 except ValueError as exc:raise HTTPException(503,"SMTP_PORT must be a valid port number.") from exc
 config_errors=[]
 if not username:config_errors.append("SMTP_USERNAME")
 if not password:config_errors.append("SMTP_PASSWORD")
 if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",recipient):config_errors.append("CONTACT_EMAIL")
 if not host:config_errors.append("SMTP_HOST")
 if not 1<=port<=65535:config_errors.append("SMTP_PORT")
 if config_errors:raise HTTPException(503,"Email configuration is incomplete or invalid: "+", ".join(config_errors)+". Set these values before starting the backend.")
 mail=EmailMessage();mail["Subject"]="New portfolio contact message";mail["From"]=username;mail["To"]=recipient;mail["Reply-To"]=sender
 mail.set_content(f"Name: {name}\nEmail: {sender}\n\n{message}")
 try:
  with smtplib.SMTP(host,port,timeout=15) as smtp:
   smtp.starttls(context=ssl.create_default_context());smtp.login(username,password);smtp.send_message(mail)
 except smtplib.SMTPAuthenticationError as exc:
  logging.exception("Gmail rejected portfolio contact SMTP authentication")
  raise HTTPException(502,"Gmail rejected SMTP authentication. Check that SMTP_USERNAME is aicourse005@gmail.com and SMTP_PASSWORD is the current Google App Password.") from exc
 except (smtplib.SMTPException,OSError) as exc:
  logging.exception("Failed to deliver portfolio contact message")
  raise HTTPException(502,"Your message could not be sent right now. Please try again later or email me directly.") from exc
 return {"ok":True,"message":"Thanks, your message has been sent. I will reply soon."}
@app.post("/api/admin/login")
def login(password:str=Form(...)):
 if not secrets.compare_digest(password,PASSWORD):raise HTTPException(401,"Incorrect password")
 return {"ok":True,"admin_key":PASSWORD}
@app.get("/api/reviews")
def public_reviews():
 with conn() as c:rows=c.execute("SELECT id,name,role,rating,review,created_at FROM reviews WHERE status='approved' ORDER BY id DESC").fetchall()
 return [dict(x) for x in rows]
@app.post("/api/reviews")
def submit_review(name:str=Form(...),role:str=Form(""),rating:int=Form(5),review:str=Form(...)):
 name=name.strip();role=role.strip();review=review.strip()
 if not name or len(name)>100 or len(role)>120 or not review or len(review)>3000 or rating not in range(1,6):raise HTTPException(400,"Check the review fields and keep the review under 3000 characters.")
 with conn() as c:c.execute("INSERT INTO reviews(name,role,rating,review,status) VALUES(?,?,?,?, 'pending')",(name,role,rating,review))
 return {"ok":True,"message":"Thank you! Your review is awaiting approval."}
@app.get("/api/admin/reviews")
def reviews(x_admin_key:str|None=Header(default=None)):
 auth(x_admin_key)
 with conn() as c:rows=c.execute("SELECT * FROM reviews ORDER BY id DESC").fetchall()
 return [dict(x) for x in rows]
@app.post("/api/admin/reviews/{rid}/approve")
def approve(rid:int,x_admin_key:str|None=Header(default=None)):
 auth(x_admin_key)
 with conn() as c:cur=c.execute("UPDATE reviews SET status='approved' WHERE id=?",(rid,))
 if not cur.rowcount:raise HTTPException(404,"Review not found")
 return {"ok":True}
@app.delete("/api/admin/reviews/{rid}")
def delete_review(rid:int,x_admin_key:str|None=Header(default=None)):
 auth(x_admin_key)
 with conn() as c:c.execute("DELETE FROM reviews WHERE id=?",(rid,))
 return {"ok":True}
@app.get("/api/projects/{slug}/screenshots")
def get_images(slug:str):
 with conn() as c:rows=c.execute("SELECT id,filename,caption FROM screenshots WHERE project=? ORDER BY id DESC",(slug,)).fetchall()
 return [{"id":x["id"],"url":"/uploads/projects/"+x["filename"],"caption":x["caption"] or ""} for x in rows]
@app.post("/api/admin/projects/{slug}/screenshots")
async def add_image(slug:str,file:UploadFile=File(...),caption:str=Form(""),x_admin_key:str|None=Header(default=None)):
 auth(x_admin_key)
 if slug not in {"flowsync","neuraxis","shopmate"}:raise HTTPException(400,"Unknown project")
 ext=Path(file.filename or "").suffix.lower()
 if ext not in {".jpg",".jpeg",".png",".webp"}:raise HTTPException(400,"Only JPG, PNG or WEBP")
 data=await file.read()
 if len(data)>12*1024*1024:raise HTTPException(413,"Image max size is 12 MB")
 name=f"{slug}-{uuid.uuid4().hex}{ext}";(IMG/name).write_bytes(data)
 with conn() as c:cur=c.execute("INSERT INTO screenshots(project,filename,caption) VALUES(?,?,?)",(slug,name,caption.strip()))
 return {"ok":True,"id":cur.lastrowid}
@app.delete("/api/admin/screenshots/{iid}")
def remove_image(iid:int,x_admin_key:str|None=Header(default=None)):
 auth(x_admin_key)
 with conn() as c:
  row=c.execute("SELECT filename FROM screenshots WHERE id=?",(iid,)).fetchone()
  if not row:raise HTTPException(404,"Image not found")
  c.execute("DELETE FROM screenshots WHERE id=?",(iid,))
 (IMG/row["filename"]).unlink(missing_ok=True);return {"ok":True}
@app.post("/api/admin/resume")
async def set_resume(file:UploadFile=File(...),x_admin_key:str|None=Header(default=None)):
 auth(x_admin_key)
 if Path(file.filename or "").suffix.lower()!=".pdf":raise HTTPException(400,"Upload a PDF")
 data=await file.read()
 if len(data)>15*1024*1024:raise HTTPException(413,"CV max size is 15 MB")
 for f in CV.glob("*"):f.unlink(missing_ok=True)
 (CV/f"Eftakher_{uuid.uuid4().hex[:8]}.pdf").write_bytes(data)
 return {"ok":True,"message":"CV uploaded/replaced successfully."}
@app.get("/api/admin/resume")
def cv_status(x_admin_key:str|None=Header(default=None)):
 auth(x_admin_key);fs=list(CV.glob("*.pdf"))
 return {"uploaded":bool(fs),"filename":fs[0].name if fs else None}
app.mount("/uploads",StaticFiles(directory=UP),name="uploads")
app.mount("/",StaticFiles(directory=BASE,html=True),name="site")
