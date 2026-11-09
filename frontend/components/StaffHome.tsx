"use client";
import { useCallback, useEffect, useState, useRef, Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { api } from "../lib/api";
import StaffDashboard from "./StaffDashboard";
import "../app/personal/dashboard.css";
export type WorkModule = {id:string;label:string;href:string;mode:"read"|"operate"};
type WorkItem = {id:string;kind:string;title:string;school_name:string;service_name:string;href:string;action:string;due:string|null;created_at:string;date_label:string;priority:number;blocker:string};
type Workspace = {name:string;director:boolean;modules:WorkModule[];functions:{id:number;role:string;school_name:string;service_name:string;substitute:boolean;ends:string}[];schools:{id:number;name:string}[];counts:Record<string,number>;results:WorkItem[];count:number;next:string|null;previous:string|null};
export function WorkNavigation({modules}:{modules:WorkModule[]}) {
 return <nav aria-label="Navegación de trabajo">{modules.map(m=><Link key={m.id} href={m.href.startsWith('/personal') ? m.href+(m.href.includes('?')?'&':'?')+'espacio=personal' : m.href}>{m.label}{m.mode==='read'?' · Consulta':''}</Link>)}</nav>;
}
export function StaffPlanNavigation(){
 const [modules,setModules]=useState<WorkModule[]>([]);
 useEffect(()=>{let active=true;api<{modules:WorkModule[]}>('staff/workspace/?context=1').then(r=>{if(active)setModules(r.modules)}).catch(()=>{if(active)setModules([])});return()=>{active=false}},[]);
 return <WorkNavigation modules={modules}/>;
}
export default function StaffHome({username}:{username:string}){
 return <Suspense fallback={<p>Cargando tu espacio…</p>}><Home username={username}/></Suspense>;
}
function Home({username}:{username:string}){
 const [data,setData]=useState<Workspace>(),[error,setError]=useState(''),[group,setGroup]=useState('attention'),[page,setPage]=useState(1),[loading,setLoading]=useState(true);
 const params=useSearchParams();
 const [personal,setPersonal]=useState(params.get('seccion')==='pendientes');
 useEffect(()=>{setPersonal(params.get('seccion')==='pendientes')},[params]);
 const revision=useRef(0);
 const refresh=useCallback(async()=>{
   const token=++revision.current;setLoading(true);
   try{const value=await api<Workspace>(`staff/workspace/?group=${group}&page=${page}`);if(token===revision.current){setData(value);setError('')}}
   catch{if(token===revision.current){if(page>1){setPage(1)}else{setError('No pudimos cargar tus pendientes. Intenta de nuevo.');setData(undefined)}}}
   finally{if(token===revision.current)setLoading(false)}
 },[group,page]);
 useEffect(()=>{let alive=true;const load=()=>{if(alive)void refresh()};load();
 const resume=()=>{if(document.visibilityState==='visible')load()};const timer=setInterval(resume,60000);
 window.addEventListener('focus',resume);document.addEventListener('visibilitychange',resume);
 return()=>{alive=false;revision.current++;clearInterval(timer);window.removeEventListener('focus',resume);document.removeEventListener('visibilitychange',resume)};
 },[refresh]);
 if(error)return <section role="alert"><p>{error}</p><button onClick={()=>void refresh()}>Reintentar</button></section>;
 if(!data)return <p role="status">Cargando tu espacio de trabajo…</p>;
 if(data.director&&!personal)return <><button onClick={()=>setPersonal(true)}>Mis pendientes personales</button><StaffDashboard username={username} modules={data.modules}/></>;
 return <div className="academic-home">
 <aside className="home-sidebar"><span className="home-eyebrow">MI ESPACIO</span><WorkNavigation modules={data.modules}/></aside>
 <section className="home-body" aria-busy={loading}>
 <div className="home-heading"><div><h1>Mis pendientes</h1><p>{data.name}</p><p>{data.schools.map(s=>s.name).join(' · ')}</p></div></div>
 {data.functions.length>0&&<details><summary>Mis funciones vigentes</summary><ul>{data.functions.map(f=><li key={f.id}>{f.role} · {f.service_name} · {f.school_name}{f.substitute?' · Suplente':''} · Hasta {f.ends}</li>)}</ul></details>}
 {!data.director&&data.functions.length===0&&data.modules.length===2&&<p>Aún no tienes funciones asignadas.</p>}
 <div className="work-groups" role="group" aria-label="Grupos de pendientes">{Object.entries({attention:'Por atender',today:'Agenda de hoy',waiting:'En espera del usuario'}).map(([key,label])=><button key={key} aria-pressed={key===group} onClick={()=>{setPage(1);setGroup(key)}}>{label} ({data.counts[key]})</button>)}</div>
 {group==='attention'&&data.results.some(r=>r.kind==='appointment')&&<h2>Solicitudes por responder</h2>}
 {data.results.length===0?<p>No tienes pendientes en este grupo.</p>:<div className="work-items">{data.results.map(r=><article className="panel" key={r.id}>
 <p>{r.school_name} · {r.service_name}</p><h3>{r.title}</h3>
 {r.due&&<p>{r.priority===0?'Fecha vencida':r.priority===1?'Hoy':'Fecha'}: {r.due.includes('T')?new Date(r.due).toLocaleString('es-MX'):r.due}</p>}
 <p>{r.date_label}: {new Date(r.created_at).toLocaleString('es-MX')}</p>
 {r.blocker&&<p role="note">{r.blocker}. Revisa la incidencia antes de continuar.</p>}
 <Link className="work-action" href={r.href}>{r.action}</Link>
 </article>)}</div>}
 <div className="work-groups"><button disabled={!data.previous||loading} onClick={()=>setPage(p=>p-1)}>Anterior</button><span>Página {page} · {data.count} pendientes</span><button disabled={!data.next||loading} onClick={()=>setPage(p=>p+1)}>Siguiente</button></div>
 </section></div>;
}
