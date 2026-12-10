# -*- coding: utf-8 -*-
import json, re, threading, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP="SINA TRANSLATE"
VERSION="1.0 GLOBAL"
ROOT=Path.home()/"SINA_TRANSLATE"
DATA=ROOT/"data"
HISTORY=DATA/"history.json"
SETTINGS=DATA/"settings.json"
DATA.mkdir(parents=True,exist_ok=True)

LANGUAGES={
"Auto Detect":"auto","Persian":"fa","English":"en","Arabic":"ar",
"Chinese":"zh-CN","Chinese Traditional":"zh-TW","Japanese":"ja",
"Korean":"ko","French":"fr","German":"de","Spanish":"es","Italian":"it",
"Portuguese":"pt","Russian":"ru","Turkish":"tr","Hindi":"hi","Urdu":"ur",
"Indonesian":"id","Dutch":"nl","Polish":"pl","Ukrainian":"uk",
"Greek":"el","Hebrew":"iw","Thai":"th","Vietnamese":"vi"
}
THEMES={
"Midnight":("#080b10","#10151c","#171e27","#f2f6fb","#8b98a8","#16c79a"),
"Ocean":("#061116","#0b1c24","#122a34","#edfcff","#80aab4","#32d6d0"),
"Violet":("#0d0812","#170d1e","#24132e","#fff2ff","#a990b4","#b76cff"),
"Cyber":("#050910","#0a1420","#102234","#edfbff","#7692a7","#00d9ff"),
"Emerald":("#06100b","#0c1b12","#12271a","#effff4","#7fa68e","#35dc98"),
"Gold":("#100d07","#1b160b","#29200f","#fff8e4","#b6a677","#e8c45c")
}
DEFAULT={
"theme":"Midnight","ai_url":"https://api.openai.com/v1/chat/completions",
"ai_model":"gpt-4o-mini","ai_key":"","ai_temperature":0.5,
"ai_system":("You are SINA AI inside a professional translation application. "
"Help with translation, rewriting, explanations and language learning. "
"Preserve meaning and natural wording. Answer clearly.")
}

def load(path,default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception: pass
    return default

def save(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(path)

def google_translate(text,src,dst):
    q=urllib.parse.urlencode({"client":"gtx","sl":src,"tl":dst,"dt":"t","q":text})
    req=urllib.request.Request(
        "https://translate.googleapis.com/translate_a/single?"+q,
        headers={"User-Agent":"Mozilla/5.0"}
    )
    with urllib.request.urlopen(req,timeout=15) as r:
        data=json.loads(r.read().decode("utf-8","replace"))
    return "".join(x[0] for x in data[0] if x and x[0])

class AI:
    def __init__(self,s): self.s=s
    def ask(self,messages):
        body=json.dumps({
            "model":self.s["ai_model"],
            "messages":messages,
            "temperature":float(self.s["ai_temperature"])
        },ensure_ascii=False).encode()
        headers={"Content-Type":"application/json"}
        if self.s.get("ai_key"):
            headers["Authorization"]="Bearer "+self.s["ai_key"]
        req=urllib.request.Request(self.s["ai_url"],data=body,headers=headers,method="POST")
        with urllib.request.urlopen(req,timeout=90) as r:
            obj=json.loads(r.read().decode("utf-8","replace"))
        choices=obj.get("choices") or []
        if not choices: raise RuntimeError("AI provider returned no response.")
        content=choices[0].get("message",{}).get("content","")
        if isinstance(content,list):
            content="".join(x.get("text","") for x in content if isinstance(x,dict))
        return str(content).strip()

class SINA:
    def __init__(self,root):
        self.root=root
        self.s=load(SETTINGS,DEFAULT.copy())
        for k,v in DEFAULT.items(): self.s.setdefault(k,v)
        self.history=load(HISTORY,[])
        self.ai_messages=[]
        self.busy=False
        root.title(f"{APP} — {VERSION}")
        root.geometry("1320x820"); root.minsize(1000,680)
        self.style=ttk.Style()
        try:self.style.theme_use("clam")
        except Exception:pass
        self.apply_theme(); self.build()
        self.root.bind("<Control-Return>",lambda e:self.translate())
        self.root.bind("<Control-Shift-A>",lambda e:self.ai_send())
        self.root.bind("<Control-s>",lambda e:self.save_translation())
        self.root.bind("<Control-o>",lambda e:self.open_file())
        self.new_ai()

    def c(self): return THEMES[self.s["theme"]]
    def apply_theme(self):
        bg,p,p2,fg,muted,accent=self.c()
        self.root.configure(bg=bg)
        self.style.configure("TCombobox",fieldbackground=p2,background=p2,foreground=fg)
        self.style.configure("TNotebook",background=bg,borderwidth=0)
        self.style.configure("TNotebook.Tab",background=p2,foreground=fg)

    def build(self):
        bg,p,p2,fg,muted,accent=self.c()
        for w in self.root.winfo_children(): w.destroy()
        self.root.grid_columnconfigure(1,weight=1); self.root.grid_rowconfigure(0,weight=1)

        side=tk.Frame(self.root,bg=p,width=270); side.grid(row=0,column=0,sticky="ns"); side.grid_propagate(False)
        tk.Label(side,text="SINA",bg=p,fg=accent,font=("Segoe UI",25,"bold")).pack(anchor="w",padx=22,pady=(24,0))
        tk.Label(side,text="TRANSLATE",bg=p,fg=fg,font=("Segoe UI",12,"bold")).pack(anchor="w",padx=23)
        tk.Label(side,text="GLOBAL EDITION",bg=p,fg=muted,font=("Segoe UI",8,"bold")).pack(anchor="w",padx=23,pady=(2,20))
        tk.Button(side,text="▣  Translator",command=lambda:self.pages.select(0),bg=accent,fg=bg,bd=0,pady=10).pack(fill="x",padx=18,pady=4)
        tk.Button(side,text="✦  SINA AI",command=lambda:self.pages.select(1),bg=p2,fg=fg,activebackground=accent,bd=0,pady=10).pack(fill="x",padx=18,pady=4)
        tk.Button(side,text="◷  Translation History",command=self.show_history,bg=p2,fg=fg,activebackground=accent,bd=0,pady=10).pack(fill="x",padx=18,pady=4)
        tk.Button(side,text="⚙  Settings",command=self.settings,bg=p2,fg=fg,activebackground=accent,bd=0,pady=10).pack(fill="x",padx=18,pady=4)
        tk.Frame(side,bg=p).pack(fill="both",expand=True)
        tk.Label(side,text="Ctrl+Enter  Translate\nCtrl+Shift+A  AI\nCtrl+S  Save\nCtrl+O  Open file",bg=p,fg=muted,justify="left",font=("Segoe UI",8)).pack(anchor="w",padx=22,pady=20)

        main=tk.Frame(self.root,bg=bg); main.grid(row=0,column=1,sticky="nsew"); main.grid_columnconfigure(0,weight=1); main.grid_rowconfigure(1,weight=1)
        head=tk.Frame(main,bg=bg); head.grid(row=0,column=0,sticky="ew")
        tk.Label(head,text=APP,bg=bg,fg=fg,font=("Segoe UI",16,"bold")).pack(side="left",padx=25,pady=20)
        self.status=tk.Label(head,text="Ready",bg=bg,fg=muted,font=("Segoe UI",9)); self.status.pack(side="left")
        tk.Button(head,text="⚙",command=self.settings,bg=bg,fg=fg,bd=0,font=("Segoe UI",14)).pack(side="right",padx=20)

        self.pages=ttk.Notebook(main); self.pages.grid(row=1,column=0,sticky="nsew",padx=18,pady=(0,18))
        tr=tk.Frame(self.pages,bg=bg); ai=tk.Frame(self.pages,bg=bg)
        self.pages.add(tr,text="  Translator  "); self.pages.add(ai,text="  SINA AI  ")
        self.build_translator(tr); self.build_ai(ai)

    def build_translator(self,parent):
        bg,p,p2,fg,muted,accent=self.c()
        parent.grid_columnconfigure(0,weight=1); parent.grid_columnconfigure(1,weight=1); parent.grid_rowconfigure(1,weight=1)
        top=tk.Frame(parent,bg=bg); top.grid(row=0,column=0,columnspan=2,sticky="ew",pady=(8,14)); top.grid_columnconfigure(0,weight=1); top.grid_columnconfigure(2,weight=1)
        self.src=tk.StringVar(value="Auto Detect"); self.dst=tk.StringVar(value="English")
        ttk.Combobox(top,textvariable=self.src,values=list(LANGUAGES),state="readonly").grid(row=0,column=0,sticky="ew",padx=(10,5),ipady=7)
        tk.Button(top,text="⇄",command=self.swap,bg=accent,fg=bg,bd=0,font=("Segoe UI",13,"bold"),width=4).grid(row=0,column=1,padx=6)
        ttk.Combobox(top,textvariable=self.dst,values=[x for x in LANGUAGES if x!="Auto Detect"],state="readonly").grid(row=0,column=2,sticky="ew",padx=(5,10),ipady=7)

        left=tk.Frame(parent,bg=p); left.grid(row=1,column=0,sticky="nsew",padx=(8,6)); left.grid_columnconfigure(0,weight=1); left.grid_rowconfigure(1,weight=1)
        right=tk.Frame(parent,bg=p); right.grid(row=1,column=1,sticky="nsew",padx=(6,8)); right.grid_columnconfigure(0,weight=1); right.grid_rowconfigure(1,weight=1)
        tk.Label(left,text="SOURCE TEXT",bg=p,fg=muted,font=("Segoe UI",8,"bold")).grid(row=0,column=0,sticky="w",padx=18,pady=(15,5))
        self.source=tk.Text(left,bg=p,fg=fg,insertbackground=fg,bd=0,wrap="word",font=("Segoe UI",12),padx=18,pady=15); self.source.grid(row=1,column=0,sticky="nsew",padx=10)
        b=tk.Frame(left,bg=p); b.grid(row=2,column=0,sticky="ew",padx=12,pady=10)
        tk.Button(b,text="Open file",command=self.open_file,bg=p2,fg=fg,bd=0,padx=12,pady=7).pack(side="left",padx=3)
        tk.Button(b,text="Clear",command=self.clear,bg=p2,fg=fg,bd=0,padx=12,pady=7).pack(side="left",padx=3)

        tk.Label(right,text="TRANSLATION",bg=p,fg=muted,font=("Segoe UI",8,"bold")).grid(row=0,column=0,sticky="w",padx=18,pady=(15,5))
        self.result=tk.Text(right,bg=p,fg=fg,insertbackground=fg,bd=0,wrap="word",font=("Segoe UI",12),padx=18,pady=15,state="disabled"); self.result.grid(row=1,column=0,sticky="nsew",padx=10)
        b=tk.Frame(right,bg=p); b.grid(row=2,column=0,sticky="ew",padx=12,pady=10)
        self.tbtn=tk.Button(b,text="TRANSLATE",command=self.translate,bg=accent,fg=bg,bd=0,font=("Segoe UI",10,"bold"),padx=18,pady=8); self.tbtn.pack(side="left",padx=3)
        tk.Button(b,text="Copy",command=self.copy,bg=p2,fg=fg,bd=0,padx=12,pady=7).pack(side="left",padx=3)
        tk.Button(b,text="Save",command=self.save_translation,bg=p2,fg=fg,bd=0,padx=12,pady=7).pack(side="left",padx=3)
        self.tstatus=tk.Label(b,text="Ready",bg=p,fg=muted,font=("Segoe UI",8)); self.tstatus.pack(side="right",padx=8)

    def build_ai(self,parent):
        bg,p,p2,fg,muted,accent=self.c()
        parent.grid_columnconfigure(0,weight=1); parent.grid_rowconfigure(0,weight=1)
        self.aichat=tk.Text(parent,bg=bg,fg=fg,bd=0,wrap="word",font=("Segoe UI",11),padx=25,pady=18,state="disabled"); self.aichat.grid(row=0,column=0,sticky="nsew")
        box=tk.Frame(parent,bg=p); box.grid(row=1,column=0,sticky="ew",padx=10,pady=10); box.grid_columnconfigure(0,weight=1)
        self.aiinput=tk.Text(box,height=4,bg=p,fg=fg,insertbackground=fg,bd=0,wrap="word",font=("Segoe UI",11),padx=12,pady=10); self.aiinput.grid(row=0,column=0,columnspan=2,sticky="ew")
        tk.Button(box,text="Clear",command=self.new_ai,bg=p2,fg=fg,bd=0,padx=12,pady=7).grid(row=1,column=0,sticky="w",padx=6,pady=6)
        self.aibtn=tk.Button(box,text="✦ Ask SINA AI",command=self.ai_send,bg=accent,fg=bg,bd=0,font=("Segoe UI",9,"bold"),padx=13,pady=7); self.aibtn.grid(row=1,column=1,sticky="e",padx=6,pady=6)

    def translate(self):
        if self.busy:return
        text=self.source.get("1.0","end-1c").strip()
        if not text:return
        src=LANGUAGES[self.src.get()]; dst=LANGUAGES[self.dst.get()]
        if src==dst and src!="auto": self.set_result(text); return
        self.busy=True; self.tbtn.config(state="disabled"); self.tstatus.config(text="Translating…"); self.status.config(text="Translating…")
        threading.Thread(target=self.worker,args=(text,src,dst),daemon=True).start()

    def worker(self,text,src,dst):
        try:
            result=google_translate(text,src,dst); mode="Live translation"
        except Exception:
            result="Translation service is unavailable. Check internet and try again."; mode="Unavailable"
        self.root.after(0,lambda:self.finish(text,result,mode))

    def finish(self,text,result,mode):
        self.set_result(result); self.busy=False; self.tbtn.config(state="normal"); self.tstatus.config(text=mode); self.status.config(text="Ready")
        self.history.insert(0,{"time":datetime.now().strftime("%Y-%m-%d %H:%M"),"source":self.src.get(),"target":self.dst.get(),"input":text[:10000],"output":result[:10000]})
        self.history=self.history[:100]; save(HISTORY,self.history)

    def set_result(self,text):
        self.result.config(state="normal"); self.result.delete("1.0","end"); self.result.insert("1.0",text); self.result.config(state="disabled")

    def copy(self):
        x=self.result.get("1.0","end-1c")
        if x.strip(): self.root.clipboard_clear(); self.root.clipboard_append(x); self.tstatus.config(text="Copied")

    def clear(self):
        self.source.delete("1.0","end"); self.set_result(""); self.tstatus.config(text="Ready")

    def swap(self):
        a,b=self.src.get(),self.dst.get()
        if a=="Auto Detect": a=b; b="English" if b!="English" else "Persian"
        self.src.set(b); self.dst.set(a)
        x=self.source.get("1.0","end-1c"); y=self.result.get("1.0","end-1c")
        self.source.delete("1.0","end"); self.source.insert("1.0",y); self.set_result(x)

    def open_file(self):
        path=filedialog.askopenfilename(filetypes=[("Text/code","*.txt *.md *.py *.json *.csv *.html *.css *.js"),("All files","*.*")])
        if path:
            try:
                self.source.delete("1.0","end"); self.source.insert("1.0",Path(path).read_text(encoding="utf-8",errors="replace")[:200000])
            except Exception as e: messagebox.showerror("Open file",str(e))

    def save_translation(self):
        x=self.result.get("1.0","end-1c")
        if not x.strip():return
        path=filedialog.asksaveasfilename(defaultextension=".txt",filetypes=[("Text","*.txt"),("All files","*.*")])
        if path: Path(path).write_text(x,encoding="utf-8")

    def show_history(self):
        bg,p,p2,fg,muted,accent=self.c()
        w=tk.Toplevel(self.root); w.title("Translation History"); w.geometry("900x600"); w.configure(bg=p)
        lb=tk.Listbox(w,bg=p,fg=fg,selectbackground=accent,selectforeground=bg,bd=0,font=("Segoe UI",9)); lb.pack(side="left",fill="both",expand=True,padx=15,pady=15)
        pv=tk.Text(w,bg=p2,fg=fg,bd=0,wrap="word"); pv.pack(side="right",fill="both",expand=True,padx=15,pady=15)
        for h in self.history: lb.insert("end",f"{h['time']} | {h['source']} → {h['target']} | {h['input'][:45]}")
        def pick(_=None):
            if lb.curselection():
                h=self.history[lb.curselection()[0]]; pv.delete("1.0","end"); pv.insert("1.0",f"{h['source']} → {h['target']}\n\nINPUT:\n{h['input']}\n\nTRANSLATION:\n{h['output']}")
        lb.bind("<<ListboxSelect>>",pick)

    def new_ai(self):
        self.ai_messages=[{"role":"system","content":self.s["ai_system"]}]
        if hasattr(self,"aichat"):
            self.aichat.config(state="normal"); self.aichat.delete("1.0","end")
            self.aichat.insert("end","SINA AI\n","role" if False else "end")
            self.aichat.insert("end","Ask me to translate, rewrite, explain or practice a language.\n\n")
            self.aichat.config(state="disabled")

    def ai_send(self):
        if self.busy:return
        text=self.aiinput.get("1.0","end-1c").strip()
        if not text:return
        self.aiinput.delete("1.0","end"); self.ai_messages.append({"role":"user","content":text}); self.render_ai()
        self.busy=True; self.aibtn.config(state="disabled"); self.status.config(text="SINA AI is thinking…")
        threading.Thread(target=self.ai_worker,daemon=True).start()

    def ai_worker(self):
        try: answer=AI(self.s).ask(self.ai_messages)
        except Exception as e: answer=f"AI connection error:\n\n{e}\n\nCheck Settings."
        self.root.after(0,lambda:self.ai_finish(answer))

    def ai_finish(self,answer):
        self.ai_messages.append({"role":"assistant","content":answer}); self.busy=False; self.aibtn.config(state="normal"); self.status.config(text="Ready"); self.render_ai()

    def render_ai(self):
        self.aichat.config(state="normal"); self.aichat.delete("1.0","end")
        for m in self.ai_messages:
            if m["role"]=="system":continue
            self.aichat.insert("end",("YOU\n" if m["role"]=="user" else "SINA AI\n"),"end")
            self.aichat.insert("end",m["content"]+"\n\n")
        self.aichat.config(state="disabled"); self.aichat.see("end")

    def settings(self):
        bg,p,p2,fg,muted,accent=self.c()
        w=tk.Toplevel(self.root); w.title("SINA TRANSLATE Settings"); w.geometry("620x655"); w.configure(bg=p)
        body=tk.Frame(w,bg=p); body.pack(fill="both",expand=True,padx=28,pady=20)
        def label(x):tk.Label(body,text=x,bg=p,fg=muted,font=("Segoe UI",8,"bold")).pack(anchor="w",pady=(12,4))
        def field(x,secret=False):
            e=tk.Entry(body,bg=p2,fg=fg,insertbackground=fg,relief="flat",show="*" if secret else ""); e.insert(0,str(x)); e.pack(fill="x",ipady=8); return e
        label("THEME"); tv=tk.StringVar(value=self.s["theme"]); ttk.Combobox(body,textvariable=tv,values=list(THEMES),state="readonly").pack(fill="x")
        label("AI ENDPOINT"); url=field(self.s["ai_url"])
        label("AI MODEL"); model=field(self.s["ai_model"])
        label("AI API KEY"); key=field(self.s.get("ai_key",""),True)
        label("AI TEMPERATURE"); temp=field(self.s["ai_temperature"])
        label("AI SYSTEM PROMPT"); prompt=tk.Text(body,height=7,bg=p2,fg=fg,insertbackground=fg,bd=0,wrap="word"); prompt.pack(fill="x"); prompt.insert("1.0",self.s["ai_system"])
        def apply():
            try:t=float(temp.get() or ".5")
            except: messagebox.showerror("Settings","Temperature must be a number."); return
            self.s.update({"theme":tv.get(),"ai_url":url.get().strip(),"ai_model":model.get().strip(),"ai_key":key.get(),"ai_temperature":t,"ai_system":prompt.get("1.0","end-1c").strip()})
            save(SETTINGS,self.s); w.destroy(); self.apply_theme(); self.build(); self.new_ai()
        tk.Button(body,text="SAVE & APPLY",command=apply,bg=accent,fg=bg,bd=0,pady=10,font=("Segoe UI",10,"bold")).pack(fill="x",pady=25)

if __name__=="__main__":
    root=tk.Tk()
    SINA(root)
    root.mainloop()
