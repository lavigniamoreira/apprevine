// Locais com histórico de alagamento (levantamento inicial em notícias, Prefeitura e UFRGS; NÃO é mapa oficial).
// Para ampliar: adicione {n:nome, la:latitude, lo:longitude, h:histórico}. Coordenadas aproximadas.
const AREAS=[
{n:"Sarandi",la:-29.99,lo:-51.12,h:"enchente de 2024 e alagamentos posteriores"},
{n:"Humaitá",la:-29.98,lo:-51.19,h:"pontos recorrentes; entorno da Arena"},
{n:"Farrapos",la:-29.99,lo:-51.20,h:"pontos recorrentes de alagamento"},
{n:"4º Distrito",la:-30.01,lo:-51.20,h:"drenagem afetada pela enchente de 2024"},
{n:"Santa Maria Goretti",la:-30.01,lo:-51.17,h:"alaga com chuva forte e rápida"},
{n:"Jardim Leopoldina",la:-30.01,lo:-51.12,h:"ruas alagadas em julho de 2026"},
{n:"Centro Histórico",la:-30.03,lo:-51.23,h:"alaga com muito volume em pouco tempo"},
{n:"Menino Deus",la:-30.05,lo:-51.22,h:"água volta pelos bueiros"},
{n:"Praia de Belas",la:-30.05,lo:-51.23,h:"água volta pelos bueiros"},
{n:"Restinga",la:-30.15,lo:-51.14,h:"problemas históricos de drenagem"}];
const COR=["⚪ sem sinal","🟡 atenção","🟠 alto","🔴 muito alto"];

// Maior chuva em 1 h e em 24 h nas próximas 48 h
function resumo(h,agora){
  const i=h.time.findIndex(t=>t*1000>=agora-36e5);
  const p=i<0?[]:h.precipitation.slice(i,i+48).map(x=>x||0);
  if(!p.length)return null;
  let d=0,quando=null;
  for(let k=0;k<p.length;k++){d=Math.max(d,p.slice(k,k+24).reduce((a,b)=>a+b,0));if(!quando&&p[k]>=5)quando=h.time[i+k]*1000}
  return{h:Math.max(...p),d,quando};
}
// Combina previsão de chuva com o alerta de chuva do INMET (limiares inspirados nos avisos do INMET)
function nivelRisco(r,alerta){
  const c=!r?0:(r.h>=30||r.d>=80)?3:(r.h>=20||r.d>=50)?2:(r.h>=10||r.d>=30)?1:0;
  return Math.max(c,alerta);
}
async function previsao(){
  const u="https://api.open-meteo.com/v1/forecast?latitude="+AREAS.map(a=>a.la)+"&longitude="+AREAS.map(a=>a.lo)+"&hourly=precipitation&forecast_days=3&timeformat=unixtime&timezone=America%2FSao_Paulo";
  const r=await fetch(u,{signal:AbortSignal.timeout(8000)});if(!r.ok)throw 0;
  return(await r.json()).map(x=>resumo(x.hourly,Date.now()));
}
if(typeof module!=="undefined")module.exports={resumo,nivelRisco};
