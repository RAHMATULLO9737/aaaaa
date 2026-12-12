import React, { useEffect, useState } from 'react';
import { Scissors, HeartPulse, Car, Smile, Dumbbell, Store, CalendarCheck, Wrench, Clock, PlusCircle,
  Search, ChevronRight, ArrowLeft, LogOut } from 'lucide-react';

// Servis turiga qarab belgi va rang
function look(category = '') {
  const c = category.toLowerCase();
  if (/salon|go.zal|sartarosh/.test(c)) return [Scissors, 'pink'];
  if (/stomat|tish/.test(c)) return [Smile, 'cyan'];
  if (/klinik|shifo/.test(c)) return [HeartPulse, 'red'];
  if (/avto/.test(c)) return [Car, 'blue'];
  if (/fit|sport/.test(c)) return [Dumbbell, 'orange'];
  return [Store, 'violet'];
}
function Badge({ category }) {
  const [Icon, color] = look(category);
  return <i className={'ico ' + color}><Icon size={28} /></i>;
}
const ICONS = { 'Servislar': Store, 'Bronlarim': CalendarCheck, 'Bronlar': CalendarCheck,
  'Xizmatlar': Wrench, 'Bo‘sh vaqt': Clock, 'Yangi servis': PlusCircle };

const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '');
const tg = window.Telegram?.WebApp;
tg?.ready();
tg?.expand();

const MONTHS = ['yanvar','fevral','mart','aprel','may','iyun','iyul','avgust','sentabr','oktabr','noyabr','dekabr'];
const day = v => { const d = new Date(v); return `${d.getDate()}-${MONTHS[d.getMonth()]}`; };
const time = v => new Date(v).toTimeString().slice(0, 5);
const money = v => `${v.toLocaleString('ru-RU')} so‘m`;
const read = () => { try { return JSON.parse(localStorage.getItem('nb')); } catch { return null; } };

async function req(path, body, method) {
  const token = read()?.access_token;
  const res = await fetch(API + path, {
    method: method || (body ? 'POST' : 'GET'),
    headers: { 'Content-Type': 'application/json', ...(token && { Authorization: `Bearer ${token}` }) },
    body: body && JSON.stringify(body)
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && token) { localStorage.removeItem('nb'); location.reload(); }
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Ma’lumotlarni tekshiring');
  }
  return data;
}

// Ikki marta bosiladigan tugma (tasodifan o'chirib yubormaslik uchun)
function Confirm({ label, onYes }) {
  const [ask, setAsk] = useState(false);
  return <button className="btn danger" onClick={() => { if (ask) onYes(); setAsk(!ask); }}>
    {ask ? 'Tasdiqlaysizmi?' : label}</button>;
}

function Form({ fields, button, onSend }) {
  const [v, setV] = useState({});
  return <form className="card" onSubmit={async e => {
    e.preventDefault();
    const form = e.target;
    if (await onSend(v)) { setV({}); form.reset(); }
  }}>
    {fields.map(([key, label, type = 'text', required = true]) =>
      <label key={key}>{label}
        <input type={type} required={required} minLength={type === 'password' ? 8 : undefined}
          onChange={e => setV({ ...v, [key]: e.target.value })} />
      </label>)}
    <button className="btn">{button}</button>
  </form>;
}

// Servis raqami va xaritada manzili
function Contact({ name, address, phone }) {
  const map = 'https://yandex.uz/maps/?text=' + encodeURIComponent(`${name}, ${address}`);
  return <div className="contact">
    <p>📍 {address || 'Manzil ko‘rsatilmagan'}<br />
      📞 {phone ? <a href={'tel:' + phone}>{phone}</a> : 'Raqam ko‘rsatilmagan'}</p>
    <a className="btn" href={map} target="_blank" rel="noreferrer">Xaritada ko‘rish</a>
  </div>;
}

function Bookings({ list, admin, cancel }) {
  if (!list.length) return <p className="empty">Hozircha bronlar yo‘q</p>;
  return list.map(b => <div className="card" key={b.id}>
    <div className="row"><b>{day(b.starts_at)}, {time(b.starts_at)}</b>
      <span className={'badge ' + b.status}>{b.status === 'confirmed' ? 'Tasdiqlangan' : 'Bekor qilingan'}</span></div>
    <p>{admin ? <>👤 {b.customer}<br />📞 {b.phone ? <a href={'tel:' + b.phone}>{b.phone}</a> : 'Raqam yo‘q'}</> : b.organization}<br />{b.service} · {money(b.price)}</p>
    {!admin && b.status === 'confirmed' && <Contact name={b.organization} address={b.address} phone={b.org_phone} />}
    {b.status === 'confirmed' && <Confirm label="Bronni bekor qilish" onYes={() => cancel(b.id)} />}
  </div>);
}

export default function App() {
  const [session, setSession] = useState(read);
  const [register, setRegister] = useState(false);
  const [tab, setTab] = useState(0);
  const [data, setData] = useState(null);
  const [org, setOrg] = useState(null);
  const [query, setQuery] = useState('');
  const [pick, setPick] = useState('');
  const [date, setDate] = useState('');
  const [cat, setCat] = useState('');
  const [msg, setMsg] = useState('');
  const role = session?.user.role;

  const source = role === 'customer' ? (tab ? '/me/bookings' : '/organizations')
    : role === 'org_admin' ? '/org-admin/panel' : '/super-admin/organizations';

  async function load() {
    try { setData({ source, value: await req(source) }); } catch (e) { setMsg(e.message); }
  }
  useEffect(() => { if (session) load(); }, [session, source]);

  async function act(path, body, ok, method) {
    try {
      await req(path, body, method || 'POST');
      setMsg(ok);
      await load();
      return true;
    } catch (e) { setMsg(e.message); return false; }
  }
  async function openOrg(id) {
    try {
      const full = await req('/organizations/' + id);
      setOrg(full); setDate(''); setPick(String(full.services[0]?.id || ''));
    } catch (e) { setMsg(e.message); }
  }
  async function auth(v) {
    try {
      const result = await req(register ? '/auth/register' : '/auth/login',
        { ...v, telegram_id: tg?.initDataUnsafe?.user?.id });
      localStorage.setItem('nb', JSON.stringify(result));
      setSession(result); setTab(0); setMsg('');
      return true;
    } catch (e) { setMsg(e.message); return false; }
  }
  const logout = () => { localStorage.removeItem('nb'); setSession(null); setData(null); setOrg(null); };
  const cancel = id => act(`/bookings/${id}/cancel`, null, 'Bron bekor qilindi');
  const toast = msg && <div className="toast" onClick={() => setMsg('')}>{msg} ✕</div>;

  if (!session) return <main className="auth">
    <div className="hero center"><i className="logo">N</i><h1>NewBron</h1>
      <p>Salon, klinika va avtoservisga navbatsiz yoziling</p></div>
    <h2>{register ? 'Ro‘yxatdan o‘tish' : 'Xush kelibsiz!'}</h2>
    <Form key={String(register)} onSend={auth} button={register ? 'Ro‘yxatdan o‘tish' : 'Kirish'}
      fields={[...(register ? [['full_name', 'Ism familiya'], ['phone', 'Telefon raqam', 'tel']] : []),
        ['email', 'Elektron pochta', 'email'], ['password', 'Parol', 'password']]} />
    <button className="link" onClick={() => setRegister(!register)}>
      {register ? 'Hisobim bor — kirish' : 'Ro‘yxatdan o‘tish'}</button>
    {toast}
  </main>;

  const tabs = role === 'customer' ? ['Servislar', 'Bronlarim']
    : role === 'org_admin' ? ['Bronlar', 'Xizmatlar', 'Bo‘sh vaqt'] : ['Servislar', 'Yangi servis'];
  const v = data?.source === source ? data.value : null;
  let page = <p className="empty">Yuklanmoqda… (birinchi safar 1 daqiqagacha)</p>;

  if (v && role === 'customer' && tab === 1) page = <Bookings list={v} cancel={cancel} />;
  else if (v && role === 'customer' && org) {
    const slots = org.slots.filter(s => String(s.service_id) === pick);
    const days = [...new Set(slots.map(s => day(s.starts_at)))].slice(0, 7);
    const current = days.includes(date) ? date : days[0];
    page = <>
      <button className="link" onClick={() => setOrg(null)}><ArrowLeft size={20} /> Orqaga</button>
      <div className={'hero ' + look(org.category)[1]}><small>{org.category}</small><h1>{org.name}</h1></div>
      <div className="card"><Contact name={org.name} address={org.address} phone={org.phone} /></div>
      <h3>1. Xizmatni tanlang</h3>
      {org.services.map(s => <button key={s.id} className={'card pick' + (pick === String(s.id) ? ' on' : '')}
        onClick={() => setPick(String(s.id))}><b>{s.name}</b>
        <span>⏱ {s.duration_minutes} daqiqa</span><strong>{money(s.price)}</strong></button>)}
      <h3>2. Kunni tanlang</h3>
      <div className="chips">{days.map(d => <button key={d} className={d === current ? 'on' : ''}
        onClick={() => setDate(d)}>{d}</button>)}</div>
      {!slots.length && <p className="empty">Bo‘sh vaqt yo‘q</p>}
      {!!slots.length && <h3>3. Vaqtni tanlang</h3>}
      <div className="times">
        {slots.filter(s => day(s.starts_at) === current).map(s => <Confirm key={s.id} label={time(s.starts_at)}
          onYes={async () => {
            if (await act('/bookings', { slot_id: s.id }, 'Bron tasdiqlandi!')) { setOrg(null); setTab(1); }
            else openOrg(org.id);
          }} />)}
      </div>
    </>;
  } else if (v && role === 'customer') page = <>
    <div className="hero"><h1>Vaqtingizni<br />band qiling</h1><p>{v.length} ta servis sizni kutmoqda</p></div>
    <div className="search"><Search size={22} />
      <input placeholder="Servis qidirish…" value={query} onChange={e => setQuery(e.target.value)} /></div>
    <div className="chips">{['', ...new Set(v.map(o => o.category))].map(c =>
      <button key={c} className={c === cat ? 'on' : ''} onClick={() => setCat(c)}>{c || 'Hammasi'}</button>)}</div>
    {v.filter(o => (!cat || o.category === cat) &&
        `${o.name} ${o.category} ${o.address}`.toLowerCase().includes(query.toLowerCase()))
      .map(o => <button className="card org" key={o.id} onClick={() => openOrg(o.id)}>
        <Badge category={o.category} />
        <div><b>{o.name}</b><small>{o.category}</small><small>📍 {o.address}</small></div>
        <ChevronRight /></button>)}
  </>;
  else if (v && role === 'org_admin') page = [
    <Bookings list={v.bookings} admin cancel={cancel} />,
    <>
      {v.services.map(s => <div className="card" key={s.id}><b>{s.name}</b>
        <p>{s.duration_minutes} daqiqa · {money(s.price)}</p>
        <Confirm label="O‘chirish" onYes={() => act('/org-admin/services/' + s.id, null, 'O‘chirildi', 'DELETE')} /></div>)}
      <h3>Yangi xizmat</h3>
      <Form button="Qo‘shish" onSend={f => act('/org-admin/services', f, 'Xizmat qo‘shildi')}
        fields={[['name', 'Nomi'], ['duration_minutes', 'Davomiyligi (daqiqa)', 'number'], ['price', 'Narxi (so‘m)', 'number']]} />
    </>,
    <><form className="card" onSubmit={e => {
      e.preventDefault();
      const f = new FormData(e.target);
      act('/org-admin/slots', { service_id: f.get('s'), starts_at: new Date(f.get('t')).toISOString() }, 'Vaqt qo‘shildi');
    }}>
      <label>Xizmat<select name="s" required><option value="">Tanlang</option>
        {v.services.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
      <label>Sana va vaqt<input name="t" type="datetime-local" required /></label>
      <button className="btn">Vaqt qo‘shish</button>
    </form>
    <h3>Bo‘sh vaqtlar ({v.slots.length})</h3>
    {!v.slots.length && <p className="empty">Bo‘sh vaqt yo‘q</p>}
    {[...new Set(v.slots.map(s => day(s.starts_at)))].slice(0, 7).map(d => <div className="card" key={d}>
      <b>{d}</b>
      {v.slots.filter(s => day(s.starts_at) === d).map(s => <p key={s.id}>{time(s.starts_at)} · {s.service}</p>)}
    </div>)}</>
  ][tab];
  else if (v && tab === 0) page = v.map(o => <div className="card" key={o.id}>
    <div className="row"><b>{o.name}</b><span className={'badge ' + (o.active ? 'confirmed' : 'cancelled')}>
      {o.active ? 'Ruxsat berilgan' : 'O‘chirilgan'}</span></div>
    <p>Tel: {o.phone || '—'}<br />Telegram ID: {o.telegram_id || '—'}<br />Admin: {o.admin_email || 'yo‘q'}</p>
    <Confirm label={o.active ? 'Servisni o‘chirish' : 'Qayta yoqish'}
      onYes={() => act(`/super-admin/organizations/${o.id}/toggle`, null, 'Saqlandi')} />
  </div>);
  else if (v) page = <Form button="Servisni ochish"
    onSend={f => act('/super-admin/organizations', { ...f, telegram_id: f.telegram_id || 0 }, 'Servis ochildi')}
    fields={[['name', 'Servis nomi'], ['category', 'Turi (salon, klinika…)'], ['address', 'Manzil'],
      ['phone', 'Telefon raqam', 'tel'], ['telegram_id', 'Telegram ID', 'number', false],
      ['admin_name', 'Admin ismi'], ['admin_email', 'Admin pochtasi', 'email'], ['admin_password', 'Admin paroli', 'password']]} />;

  return <>
    <main>
      <header><div><small>{role === 'super_admin' ? 'Bosh admin' : role === 'org_admin' ? v?.name || 'Servis admini' : 'Xush kelibsiz'}</small>
        <h2>{session.user.full_name}</h2></div><button className="round" aria-label="Chiqish" onClick={logout}><LogOut size={22} /></button></header>
      {v && role === 'org_admin' && <div className="stats">
        <div><b>{v.bookings.filter(b => b.status === 'confirmed').length}</b><small>Faol bron</small></div>
        <div><b>{v.services.length}</b><small>Xizmat</small></div>
        <div><b>{v.slots.length}</b><small>Bo‘sh vaqt</small></div></div>}
      {page}
    </main>
    {toast}
    <nav>{tabs.map((t, i) => { const Icon = ICONS[t]; return <button key={t} className={tab === i ? 'on' : ''}
      onClick={() => { setTab(i); setOrg(null); }}><Icon size={26} />{t}</button>; })}</nav>
  </>;
}
