#!/usr/bin/env python3
"""coletar: 1x/dia (usa a Llama só em notícias novas) | avisar: de hora em hora (sem IA)."""
import json, os, re, sqlite3, sys, time, unicodedata, urllib.parse as up, urllib.request as ur, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
TZ=timezone(timedelta(hours=-3))
PREFIXO=os.getenv("NTFY_PREFIXO","")  # ex.: previne-poa-x7k2
OLLAMA="http://localhost:11434/api/generate"
DEFESA_CIVIL_API = "https://redehidrometeorologica.defesacivil.rs.gov.br/graphql"
BUSCAS=["alagamento Porto Alegre","alagamento bairro Porto Alegre chuva","inundação arroio Porto Alegre",
 "área de risco enchente Porto Alegre","Dmae alagamento Porto Alegre","Defesa Civil Porto Alegre alagamento"]
BAIRROS="""Sarandi|Humaitá|Farrapos|Navegantes|São Geraldo|Floresta|Anchieta|São João|Santa Maria Goretti|Jardim Leopoldina|Rubem Berta|Passo das Pedras|Centro Histórico|Cidade Baixa|Menino Deus|Praia de Belas|Azenha|Santana|Partenon|Lomba do Pinheiro|Cristal|Cavalhada|Vila Nova|Ipanema|Guarujá|Serraria|Ponta Grossa|Belém Novo|Lami|Restinga|Hípica|Arquipélago""".split("|")
# base inicial: nome, lat, lon, histórico
BASE=[("Sarandi",-29.99,-51.12),("Humaitá",-29.98,-51.19),("Farrapos",-29.99,-51.20),("Navegantes",-30.01,-51.20),
 ("Santa Maria Goretti",-30.01,-51.17),("Jardim Leopoldina",-30.01,-51.12),("Centro Histórico",-30.03,-51.23),
 ("Menino Deus",-30.05,-51.22),("Praia de Belas",-30.05,-51.23),("Restinga",-30.15,-51.14)]

def banco(caminho="previne.db"):
    db=sqlite3.connect(caminho)
    db.executescript("""CREATE TABLE IF NOT EXISTS areas(nome TEXT PRIMARY KEY,lat REAL,lon REAL,base INT);
    CREATE TABLE IF NOT EXISTS noticias(link TEXT PRIMARY KEY,titulo TEXT,data TEXT,alagou INT);
    CREATE TABLE IF NOT EXISTS ocorrencias(bairro TEXT,link TEXT,dia TEXT,UNIQUE(bairro,link));
    CREATE TABLE IF NOT EXISTS enviados(chave TEXT PRIMARY KEY);""")
    db.executemany("INSERT OR IGNORE INTO areas VALUES(?,?,?,1)",BASE); db.commit()
    return db

def baixar(url,dados=None):
    req=ur.Request(url,data=json.dumps(dados).encode() if dados else None,headers={"User-Agent":"PrevinePOA","Content-Type":"application/json"})
    with ur.urlopen(req,timeout=120) as r: return r.read()
def limpo(t): return unicodedata.normalize("NFKD",t).encode("ascii","ignore").decode().lower()
def bairros_em(t):
    return [b for b in BAIRROS if re.search(r"\b"+limpo(b)+r"\b",limpo(t))]

def llama_confirma(titulo):
    p=f'Manchete: "{titulo}"\nA manchete diz que há ou houve alagamento ou risco de alagamento no local citado? Responda só SIM ou NAO.'
    r=json.loads(baixar(OLLAMA,{"model":"llama3.2:1b","prompt":p,"stream":False,"options":{"temperature":0,"num_predict":3}}))
    return r["response"].strip().upper().startswith("SIM")

def coletar(db,baixar=baixar,confirma=llama_confirma):
    novas=0
    for q in BUSCAS:
        try: xml=ET.fromstring(baixar("https://news.google.com/rss/search?hl=pt-BR&gl=BR&ceid=BR:pt-419&q="+up.quote(q)))
        except Exception as e: print("falha na busca",q,e); continue
        for i in xml.iter("item"):
            titulo,link,data=(i.findtext(x,"") for x in ("title","link","pubDate"))
            achados=bairros_em(titulo)
            # a IA só é chamada para notícia inédita que cita um bairro
            if not achados or db.execute("SELECT 1 FROM noticias WHERE link=?",(link,)).fetchone(): continue
            try: sim=confirma(titulo)
            except Exception as e: print("Llama indisponível:",e); db.commit(); return novas
            db.execute("INSERT INTO noticias VALUES(?,?,?,?)",(link,titulo,data,sim)); novas+=1
            if sim:
                try: dia=datetime.strptime(data[5:16],"%d %b %Y").date().isoformat()
                except ValueError: dia=data
                for b in achados: db.execute("INSERT OR IGNORE INTO ocorrencias VALUES(?,?,?)",(b,link,dia))
    # bairro novo entra após registros em 2 dias diferentes (coordenada: centro da cidade)
    db.execute("INSERT OR IGNORE INTO areas SELECT bairro,-30.03,-51.20,0 FROM ocorrencias GROUP BY bairro HAVING COUNT(DISTINCT dia)>=2")
    db.commit(); return novas

def exportar(db,destino="dados.json"):
    L=[]
    for n,la,lo,base in db.execute("SELECT * FROM areas"):
        d=db.execute("SELECT COUNT(DISTINCT dia) FROM ocorrencias WHERE bairro=?",(n,)).fetchone()[0]
        L.append({"n":n,"la":la,"lo":lo,"h":f"{d} dia(s) com notícia de alagamento" if d else "histórico de alagamento (base inicial)"})
    json.dump(L,open(destino,"w"),ensure_ascii=False)

def nivel_chuva(h):
    agora=time.time(); p=[x or 0 for t,x in zip(h["time"],h["precipitation"]) if agora-3600<=t<agora+48*3600]
    if not p: return 0
    hora=max(p); dia=max(sum(p[i:i+24]) for i in range(len(p)))
    return 3 if hora>=30 or dia>=80 else 2 if hora>=20 or dia>=50 else 1 if hora>=10 or dia>=30 else 0

def enviar(db,chave,topico,titulo,texto,nivel):
    if db.execute("SELECT 1 FROM enviados WHERE chave=?",(chave,)).fetchone(): return
    if not PREFIXO: print("[simulação]",topico,titulo); return
    baixar("https://ntfy.sh/",{"topic":f"{PREFIXO}-{topico}","title":titulo,"message":texto,"priority":5 if nivel>1 else 3})
    db.execute("INSERT INTO enviados VALUES(?)",(chave,)); db.commit()

def avisar(db,baixar=baixar):
    chuva=0; agora=datetime.now(TZ)
    try: alertas=json.loads(baixar("https://radarmeteorologico.com.br/api/v1/alertas?uf=RS"))["alertas"]
    except Exception as e: print("INMET indisponível:",e); alertas=[]
    for a in alertas:
        ini,fim=(datetime.fromisoformat(a[k]).replace(tzinfo=TZ) for k in ("inicio","fim"))
        if 4314902 not in map(int,a.get("geocodes") or a.get("codigos_ibge") or []) or fim<agora: continue
        n=a.get("nivel",1)
        if ini<agora+timedelta(hours=48) and re.search("chuva|tempestade|alagamento",a["evento"],re.I): chuva=max(chuva,n)
        enviar(db,f"inmet:{a['id']}:{n}","geral",f"{a['severidade']}: {a['evento']}",f"De {a['inicio']} até {a['fim']}. Defesa Civil: 199",n)
    for nome,la,lo,_ in db.execute("SELECT * FROM areas").fetchall():
        try: prev=nivel_chuva(json.loads(baixar(f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&hourly=precipitation&forecast_days=3&timeformat=unixtime"))["hourly"])
        except Exception: prev=0
        n=max(prev,chuva)
        if n: enviar(db,f"{nome}:{agora.date()}:{n}",limpo(nome).replace(" ","-"),f"Risco de alagamento: {nome}",
            f"Nível {['','amarelo','laranja','vermelho'][n]} nas próximas 48 h (estimativa, não oficial). Suba documentos e remédios, não atravesse água. 199 / 193",n)

if __name__=="__main__":
    db=banco(); modo=sys.argv[1] if len(sys.argv)>1 else ""
    if modo=="coletar": print(coletar(db),"notícias novas analisadas"); exportar(db)
    elif modo=="avisar": avisar(db)
    else: print("uso: python3 coletor.py coletar|avisar")
